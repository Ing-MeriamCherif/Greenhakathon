package tn.greenathon.coasteye;

import android.content.Context;
import android.content.res.AssetFileDescriptor;
import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Paint;
import android.graphics.Rect;
import android.graphics.RectF;

import com.google.ai.edge.litert.Accelerator;
import com.google.ai.edge.litert.CompiledModel;
import com.google.ai.edge.litert.TensorBuffer;

import java.io.BufferedReader;
import java.io.FileInputStream;
import java.io.InputStreamReader;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.MappedByteBuffer;
import java.nio.channels.FileChannel;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * YOLO26n-seg (Ultralytics TFLite export) running fully on the phone CPU.
 * Input  [1,3,640,640] float RGB 0..1, letterboxed with grey 114.
 * Output [1,4+nc+32,8400]: cx,cy,w,h (0..1 of 640), nc class scores (0..1), 32 mask coefficients.
 * Output [1,32,160,160]: mask prototypes. Mask = sigmoid(coef . proto) > 0.5, cropped to the box.
 */
public class Detector {
    public static final int S = 640, P = 160, NP = 32;
    public float conf = 0.50f, iou = 0.50f;
    /** Seen from a drone, one piece of litter is small: drop boxes larger than this share of the image. */
    public float maxArea = 0.30f;
    public final int nc;
    public final String[] labels;
    public static final int[] COLORS = {0xFFFF9800, 0xFF9C27B0, 0xFF00BCD4, 0xFF9E9E9E, 0xFFFFEB3B, 0xFFF44336, 0xFF8BC34A,
            0xFF3F51B5, 0xFFE91E63, 0xFF009688, 0xFF795548, 0xFF2196F3};

    private final CompiledModel model;
    private final List<TensorBuffer> inBufs, outBufs;
    private final int boxOut, protoOut, rows, anchors;
    private final Object modelLock = new Object(), drawLock = new Object();
    private final int[] pixels = new int[S * S];
    // two input arrays: one frame is prepared while the model reads the other (pipeline)
    private final float[][] chwBufs = {new float[3 * S * S], new float[3 * S * S]};
    private int chwNext = 0;
    private final Bitmap letterbox = Bitmap.createBitmap(S, S, Bitmap.Config.ARGB_8888);
    private final Paint boxPaint = new Paint(), textPaint = new Paint(), textBg = new Paint(), maskPaint = new Paint(Paint.FILTER_BITMAP_FLAG);

    public static class Det {
        public RectF box;      // in source image pixels
        public RectF box640;   // in letterboxed 640 space
        public int cls;
        public float score;
        public float[] coef = new float[NP];
    }

    /** A frame after stage 1 (letterbox + normalise), ready for the model. */
    public static class Prepared {
        public Bitmap src;
        float[] chw;
        float s;
        int w, h, nw, nh, px, py;
        public float preMs;
    }

    /** Model outputs of one frame (fresh arrays, safe to hand to another thread). */
    public static class Outputs {
        float[] pred, proto;
        public float inferMs;
    }

    public static class Result {
        public Bitmap image;
        public List<Det> dets = new ArrayList<>();
        public Map<String, Integer> counts = new LinkedHashMap<>();
        public float preMs, inferMs, postMs;
    }

    public Detector(Context ctx, int threads) throws Exception {
        // LiteRT CompiledModel API: the old Interpreter API ignored setNumThreads on this phone
        // (inference ran on ONE thread: 142 ms in the app vs 83 ms in the 4-thread benchmark).
        CompiledModel.Options o = new CompiledModel.Options(Accelerator.CPU);
        o.setCpuOptions(new CompiledModel.CpuOptions(threads, null, null));
        int tid = android.os.Process.myTid(), old = android.os.Process.getThreadPriority(tid);
        try { android.os.Process.setThreadPriority(android.os.Process.THREAD_PRIORITY_URGENT_DISPLAY); } catch (Exception ignored) { }
        model = CompiledModel.Companion.create(ctx.getAssets(), "model.tflite", o);
        try { android.os.Process.setThreadPriority(old); } catch (Exception ignored) { }
        inBufs = model.createInputBuffers(0);
        outBufs = model.createOutputBuffers(0);
        // which output is which: the mask prototypes are 32 x 160 x 160 floats
        inBufs.get(0).writeFloat(new float[3 * S * S]);
        model.run(inBufs, outBufs, 0);
        int b = 0, p = 1;
        if (outBufs.get(0).readFloat().length == NP * P * P) { b = 1; p = 0; }
        boxOut = b; protoOut = p;
        anchors = 8400;
        rows = outBufs.get(boxOut).readFloat().length / anchors;
        nc = rows - 4 - NP;
        android.util.Log.i("CoastEye", "CompiledModel CPU " + threads + " threads, outputs rows=" + rows + " nc=" + nc);

        List<String> l = new ArrayList<>();
        try (BufferedReader r = new BufferedReader(new InputStreamReader(ctx.getAssets().open("labels.txt")))) {
            String s;
            while ((s = r.readLine()) != null) if (!s.trim().isEmpty()) l.add(s.trim());
        } catch (Exception ignored) { }
        labels = new String[nc];
        for (int i = 0; i < nc; i++) labels[i] = i < l.size() ? l.get(i) : ("class " + i);

        boxPaint.setStyle(Paint.Style.STROKE);
        textPaint.setColor(Color.BLACK);
        textPaint.setAntiAlias(true);
        textPaint.setFakeBoldText(true);
    }

    public int color(int c) { return COLORS[c % COLORS.length]; }

    /** Sequential path (gallery images, in-app benchmark). */
    public Result run(Bitmap src) {
        Prepared pr = prepare(src);
        return finish(pr, infer(pr));
    }

    /** Stage 1: letterbox to 640 with grey 114, RGB 0..1, CHW. Call from ONE thread only. */
    public Prepared prepare(Bitmap src) {
        long t0 = System.nanoTime();
        Prepared pr = new Prepared();
        pr.src = src;
        int w = src.getWidth(), h = src.getHeight();
        float s = Math.min((float) S / w, (float) S / h);
        int nw = Math.round(w * s), nh = Math.round(h * s);
        int px = (S - nw) / 2, py = (S - nh) / 2;
        pr.w = w; pr.h = h; pr.s = s; pr.nw = nw; pr.nh = nh; pr.px = px; pr.py = py;
        Canvas lc = new Canvas(letterbox);
        lc.drawColor(Color.rgb(114, 114, 114));
        lc.drawBitmap(src, null, new Rect(px, py, px + nw, py + nh), maskPaint);
        letterbox.getPixels(pixels, 0, S, 0, 0, S, S);
        float[] chw = chwBufs[chwNext];
        chwNext ^= 1;
        int plane = S * S;
        final float inv = 1f / 255f;
        for (int i = 0; i < plane; i++) {
            int c = pixels[i];
            chw[i] = ((c >> 16) & 0xFF) * inv;
            chw[plane + i] = ((c >> 8) & 0xFF) * inv;
            chw[2 * plane + i] = (c & 0xFF) * inv;
        }
        pr.chw = chw;
        pr.preMs = (System.nanoTime() - t0) / 1e6f;
        return pr;
    }

    /** Stage 2: the model (4 CPU threads). */
    public Outputs infer(Prepared pr) {
        Outputs o = new Outputs();
        long t1 = System.nanoTime();
        synchronized (modelLock) {
            try {
                inBufs.get(0).writeFloat(pr.chw);
                model.run(inBufs, outBufs, 0);
                o.pred = outBufs.get(boxOut).readFloat();
                o.proto = outBufs.get(protoOut).readFloat();
            } catch (Exception e) {
                throw new RuntimeException(e);
            }
        }
        o.inferMs = (System.nanoTime() - t1) / 1e6f;
        return o;
    }

    /** Stage 3: decode boxes, NMS, masks, drawing. */
    public Result finish(Prepared fr, Outputs fo) {
        synchronized (drawLock) { return finishLocked(fr, fo); }
    }

    private Result finishLocked(Prepared fr, Outputs fo) {
        Result res = new Result();
        long t2 = System.nanoTime();
        Bitmap src = fr.src;
        int w = fr.w, h = fr.h, nw = fr.nw, nh = fr.nh, px = fr.px, py = fr.py;
        float s = fr.s;
        float[] predF = fo.pred, protoF = fo.proto;
        final int A = anchors, PP = P * P;

        // candidates
        float[] p = predF;
        List<Det> cand = new ArrayList<>();
        for (int a = 0; a < anchors; a++) {
            int best = -1; float bs = conf;
            for (int c = 0; c < nc; c++) { float v = p[(4 + c) * A + a]; if (v > bs) { bs = v; best = c; } }
            if (best < 0) continue;
            float cx = p[a] * S, cy = p[A + a] * S, bw = p[2 * A + a] * S, bh = p[3 * A + a] * S;
            if (bw * bh > maxArea * nw * nh) continue;
            Det d = new Det();
            d.box640 = new RectF(cx - bw / 2, cy - bh / 2, cx + bw / 2, cy + bh / 2);
            d.cls = best; d.score = bs;
            for (int k = 0; k < NP; k++) d.coef[k] = p[(4 + nc + k) * A + a];
            cand.add(d);
        }
        cand.sort((x, y) -> Float.compare(y.score, x.score));
        for (Det d : cand) {
            boolean keep = true;
            for (Det k : res.dets) if (k.cls == d.cls && iou(k.box640, d.box640) > iou) { keep = false; break; }
            if (keep) res.dets.add(d);
            if (res.dets.size() >= 100) break;
        }

        // masks on the 160x160 grid
        int[] ov = new int[P * P];
        float[] pr = protoF;
        for (Det d : res.dets) {
            int rgb = color(d.cls) & 0x00FFFFFF;
            int x0 = Math.max(0, (int) (d.box640.left / 4)), x1 = Math.min(P, (int) Math.ceil(d.box640.right / 4));
            int y0 = Math.max(0, (int) (d.box640.top / 4)), y1 = Math.min(P, (int) Math.ceil(d.box640.bottom / 4));
            for (int y = y0; y < y1; y++)
                for (int x = x0; x < x1; x++) {
                    float m = 0;
                    int o = y * P + x;
                    for (int k = 0; k < NP; k++) m += d.coef[k] * pr[k * PP + o];
                    // soft edge: alpha ramps over logit -2..+2, so the upscaled mask is smooth, not stair-stepped
                    if (m > -2f) {
                        int al = (int) (150 * Math.min(1f, (m + 2f) / 4f));
                        if (al > (ov[o] >>> 24)) ov[o] = (al << 24) | rgb;
                    }
                }
            d.box = new RectF((d.box640.left - px) / s, (d.box640.top - py) / s, (d.box640.right - px) / s, (d.box640.bottom - py) / s);
            d.box.intersect(0, 0, w, h);
            String n = labels[d.cls];
            Integer c = res.counts.get(n);
            res.counts.put(n, c == null ? 1 : c + 1);
        }

        // draw
        Bitmap out = src.copy(Bitmap.Config.ARGB_8888, true);
        Canvas cv = new Canvas(out);
        Bitmap ovb = Bitmap.createBitmap(ov, P, P, Bitmap.Config.ARGB_8888);
        cv.drawBitmap(ovb, new Rect(px / 4, py / 4, (px + nw) / 4, (py + nh) / 4), new Rect(0, 0, w, h), maskPaint);
        float lw = Math.max(2f, Math.min(w, h) / 200f);
        boxPaint.setStrokeWidth(lw);
        textPaint.setTextSize(Math.max(14f, Math.min(w, h) / 32f));
        for (Det d : res.dets) {
            int col = color(d.cls);
            boxPaint.setColor(col);
            cv.drawRect(d.box, boxPaint);
            String t = labels[d.cls] + " " + Math.round(d.score * 100) + "%";
            float tw = textPaint.measureText(t), th = textPaint.getTextSize();
            float ty = Math.max(th, d.box.top);
            textBg.setColor(col);
            cv.drawRect(d.box.left, ty - th, d.box.left + tw + 8, ty + 4, textBg);
            cv.drawText(t, d.box.left + 4, ty - 2, textPaint);
        }
        long t3 = System.nanoTime();
        res.image = out;
        res.preMs = fr.preMs; res.inferMs = fo.inferMs; res.postMs = (t3 - t2) / 1e6f;
        return res;
    }

    private static float iou(RectF a, RectF b) {
        float ix = Math.max(0, Math.min(a.right, b.right) - Math.max(a.left, b.left));
        float iy = Math.max(0, Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top));
        float in = ix * iy, u = a.width() * a.height() + b.width() * b.height() - in;
        return u <= 0 ? 0 : in / u;
    }
}
