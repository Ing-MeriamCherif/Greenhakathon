package tn.greenathon.coasteye;

import android.Manifest;
import android.content.pm.PackageManager;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Color;
import android.graphics.Matrix;
import android.os.Bundle;
import android.util.Log;
import android.util.Size;
import android.view.Gravity;
import android.view.ViewGroup;
import android.view.WindowManager;
import android.widget.Button;
import android.widget.FrameLayout;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.TextView;

import androidx.appcompat.app.AppCompatActivity;
import androidx.camera.core.CameraSelector;
import androidx.camera.core.ImageAnalysis;
import androidx.camera.core.ImageProxy;
import androidx.camera.core.resolutionselector.ResolutionSelector;
import androidx.camera.core.resolutionselector.ResolutionStrategy;
import androidx.camera.lifecycle.ProcessCameraProvider;
import androidx.core.app.ActivityCompat;
import androidx.core.content.ContextCompat;

import com.google.common.util.concurrent.ListenableFuture;

import java.io.InputStream;
import java.net.Inet4Address;
import java.net.InetAddress;
import java.net.NetworkInterface;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collections;
import java.util.List;
import java.util.Map;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

public class MainActivity extends AppCompatActivity {
    private static final int PORT = 8080;
    private Detector det;
    private FrameServer server;
    private ImageView view;
    private TextView info;
    private Button modeBtn, prevBtn, nextBtn;
    private final ExecutorService worker = Executors.newSingleThreadExecutor(r -> new Thread(() -> {
        try { android.os.Process.setThreadPriority(android.os.Process.THREAD_PRIORITY_URGENT_DISPLAY); } catch (Exception ignored) { }
        Log.i("CoastEye", "worker priority " + android.os.Process.getThreadPriority(android.os.Process.myTid()));
        r.run();
    }, "coasteye-worker"));
    // camera pipeline: [camExec] bitmap + prepare  ->  [inferThread] model  ->  [postExec] masks, drawing, display
    private final ExecutorService camExec = Executors.newSingleThreadExecutor(r -> new Thread(r, "coasteye-cam"));
    private final ExecutorService postExec = Executors.newSingleThreadExecutor(r -> new Thread(r, "coasteye-post"));
    private final java.util.concurrent.SynchronousQueue<Object[]> handoff = new java.util.concurrent.SynchronousQueue<>();
    private Thread inferThread;
    private volatile boolean pipelined = true;    // long press on the top text toggles it (A/B test)
    private volatile boolean galleryMode = false;
    private List<String> samples = new ArrayList<>();
    private int sampleIdx = 0;
    private long lastFrameNs = 0;
    private float fpsEma = 0;
    private String ip = "";
    private String modelName = "";
    private int threads = 4;
    private ProcessCameraProvider camProvider;
    private static final int[] THREAD_CHOICES = {2, 4, 6, 8};

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        buildUi();
        try {
            det = new Detector(this, threads);
            modelName = "YOLO26n-seg · TFLite INT8 · " + det.nc + " classes · CPU " + threads + " threads";
        } catch (Exception e) {
            info.setText("Model load failed: " + e);
            return;
        }
        try {
            String[] s = getAssets().list("samples");
            if (s != null) { samples = new ArrayList<>(Arrays.asList(s)); Collections.sort(samples); }
        } catch (Exception ignored) { }
        ip = wifiIp();
        try { server = new FrameServer(PORT); server.start(); } catch (Exception e) { server = null; }

        if (ContextCompat.checkSelfPermission(this, Manifest.permission.CAMERA) == PackageManager.PERMISSION_GRANTED) startCamera();
        else ActivityCompat.requestPermissions(this, new String[]{Manifest.permission.CAMERA}, 1);
    }

    @Override
    public void onRequestPermissionsResult(int rc, String[] p, int[] g) {
        super.onRequestPermissionsResult(rc, p, g);
        if (g.length > 0 && g[0] == PackageManager.PERMISSION_GRANTED) startCamera();
        else setGallery(true);
    }

    private void buildUi() {
        FrameLayout root = new FrameLayout(this);
        root.setBackgroundColor(Color.BLACK);
        view = new ImageView(this);
        view.setScaleType(ImageView.ScaleType.FIT_CENTER);
        root.addView(view, new FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));

        info = new TextView(this);
        info.setTextColor(Color.WHITE);
        info.setTextSize(14);
        info.setBackgroundColor(0xAA0B1D2A);
        info.setPadding(24, 60, 24, 16);
        root.addView(info, new FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT, Gravity.TOP));

        LinearLayout bar = new LinearLayout(this);
        bar.setOrientation(LinearLayout.HORIZONTAL);
        bar.setBackgroundColor(0xAA0B1D2A);
        bar.setPadding(16, 16, 16, 48);
        prevBtn = new Button(this); prevBtn.setText("◀");
        modeBtn = new Button(this); modeBtn.setText("Images drone");
        nextBtn = new Button(this); nextBtn.setText("▶");
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1);
        LinearLayout.LayoutParams lw = new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 2);
        bar.addView(prevBtn, lp); bar.addView(modeBtn, lw); bar.addView(nextBtn, lp);
        root.addView(bar, new FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT, Gravity.BOTTOM));
        setContentView(root);

        modeBtn.setOnClickListener(v -> setGallery(!galleryMode));
        info.setOnClickListener(v -> cycleThreads());
        info.setOnLongClickListener(v -> {
            pipelined = !pipelined; fpsEma = 0;
            Log.i("CoastEye", "pipeline -> " + pipelined);
            return true;
        });
        modeBtn.setOnLongClickListener(v -> { benchInApp(); return true; });
        prevBtn.setOnClickListener(v -> step(-1));
        nextBtn.setOnClickListener(v -> step(1));
        setGallery(false);
    }

    private void setGallery(boolean g) {
        if (!g && galleryMode && camProvider != null && det != null) startCamera();
        galleryMode = g;
        modeBtn.setText(g ? "Caméra" : "Images drone");
        prevBtn.setEnabled(g); nextBtn.setEnabled(g);
        if (g && det != null) showSample();
    }

    /** Tap the top text: 2 -> 4 -> 6 -> 8 CPU threads (find the fastest setting on this phone). */
    private void cycleThreads() {
        int i = 0;
        while (i < THREAD_CHOICES.length && THREAD_CHOICES[i] != threads) i++;
        final int t = THREAD_CHOICES[(i + 1) % THREAD_CHOICES.length];
        worker.execute(() -> {
            try {
                det = new Detector(this, t);
                threads = t;
                modelName = "YOLO26n-seg · TFLite INT8 · " + det.nc + " classes · CPU " + t + " threads";
                fpsEma = 0;
                Log.i("CoastEye", "threads -> " + t);
                if (galleryMode) showSample();
            } catch (Exception e) {
                runOnUiThread(() -> info.setText("Error: " + e));
            }
        });
    }

    /** Long press on the mode button: camera OFF, 20 warm-up + 100 timed runs on the current drone image. */
    private void benchInApp() {
        if (det == null || samples.isEmpty()) return;
        setGallery(true);
        if (camProvider != null) camProvider.unbindAll();
        info.setText("Benchmark dans l'appli (caméra coupée)… 20 + 100 images");
        final String name = samples.get(sampleIdx);
        worker.execute(() -> {
            try (InputStream in = getAssets().open("samples/" + name)) {
                Bitmap bm = BitmapFactory.decodeStream(in);
                for (int i = 0; i < 20; i++) det.run(bm);
                float[] inf = new float[100], tot = new float[100];
                Detector.Result r = null;
                for (int i = 0; i < 100; i++) {
                    r = det.run(bm);
                    inf[i] = r.inferMs; tot[i] = r.preMs + r.inferMs + r.postMs;
                }
                Arrays.sort(inf); Arrays.sort(tot);
                float ia = 0, ta = 0;
                for (int i = 0; i < 100; i++) { ia += inf[i] / 100; ta += tot[i] / 100; }
                String msg = String.format("BENCH app, camera off, %d threads: model avg %.1f p50 %.1f p95 %.1f ms | full avg %.1f p95 %.1f ms -> %.1f FPS",
                        threads, ia, inf[50], inf[95], ta, tot[95], 1000f / ta);
                Log.i("CoastEye", msg);
                final Detector.Result fr = r;
                runOnUiThread(() -> { view.setImageBitmap(fr.image); info.setText(msg + "\n(appui long à nouveau pour refaire ; bouton Caméra pour revenir)"); });
            } catch (Exception e) {
                runOnUiThread(() -> info.setText("Error: " + e));
            }
        });
    }

    private void step(int d) {
        if (samples.isEmpty()) return;
        sampleIdx = (sampleIdx + d + samples.size()) % samples.size();
        showSample();
    }

    private void showSample() {
        if (samples.isEmpty()) { info.setText("No images in assets/samples"); return; }
        final String name = samples.get(sampleIdx);
        worker.execute(() -> {
            try (InputStream in = getAssets().open("samples/" + name)) {
                Bitmap bm = BitmapFactory.decodeStream(in);
                // the first run on a new image is cold: show the warm time of the 3rd run (the real speed)
                Detector.Result r = det.run(bm);
                for (int k = 0; k < 2; k++) r = det.run(bm);
                show(r, "Image drone " + (sampleIdx + 1) + "/" + samples.size(), false);
            } catch (Exception e) {
                runOnUiThread(() -> info.setText("Error: " + e));
            }
        });
    }

    private void startCamera() {
        ListenableFuture<ProcessCameraProvider> f = ProcessCameraProvider.getInstance(this);
        f.addListener(() -> {
            try {
                ProcessCameraProvider cp = f.get();
                camProvider = cp;
                ResolutionSelector rs = new ResolutionSelector.Builder()
                        .setResolutionStrategy(new ResolutionStrategy(new Size(640, 480),
                                ResolutionStrategy.FALLBACK_RULE_CLOSEST_HIGHER_THEN_LOWER)).build();
                ImageAnalysis ia = new ImageAnalysis.Builder()
                        .setResolutionSelector(rs)
                        .setOutputImageFormat(ImageAnalysis.OUTPUT_IMAGE_FORMAT_RGBA_8888)
                        .setBackpressureStrategy(ImageAnalysis.STRATEGY_KEEP_ONLY_LATEST).build();
                ia.setAnalyzer(camExec, this::analyze);
                startInferLoop();
                cp.unbindAll();
                cp.bindToLifecycle(this, CameraSelector.DEFAULT_BACK_CAMERA, ia);
            } catch (Exception e) {
                runOnUiThread(() -> info.setText("Camera error: " + e));
            }
        }, ContextCompat.getMainExecutor(this));
    }

    /** Stage 1 on the camera thread. Blocks until the model thread takes the frame, so at most one frame waits. */
    private void analyze(ImageProxy img) {
        Detector d = det;
        if (galleryMode || d == null) { img.close(); return; }
        Bitmap bm;
        try {
            bm = img.toBitmap();
            int rot = img.getImageInfo().getRotationDegrees();
            if (rot != 0) {
                Matrix m = new Matrix(); m.postRotate(rot);
                bm = Bitmap.createBitmap(bm, 0, 0, bm.getWidth(), bm.getHeight(), m, true);
            }
        } finally {
            img.close();
        }
        if (!pipelined) {
            Detector.Result r = d.run(bm);
            Log.i("CoastEye", String.format("t%d frame %dx%d pre %.0f infer %.0f post %.0f ms dets %d (sequential)",
                    threads, bm.getWidth(), bm.getHeight(), r.preMs, r.inferMs, r.postMs, r.dets.size()));
            show(r, "Caméra en direct", true);
            return;
        }
        Detector.Prepared pr = d.prepare(bm);
        try { handoff.put(new Object[]{d, pr}); } catch (InterruptedException ignored) { }
    }

    /** Stage 2: the model runs back-to-back; stage 3 (drawing) overlaps with the next inference. */
    private synchronized void startInferLoop() {
        if (inferThread != null) return;
        inferThread = new Thread(() -> {
            try { android.os.Process.setThreadPriority(android.os.Process.THREAD_PRIORITY_URGENT_DISPLAY); } catch (Exception ignored) { }
            while (!Thread.currentThread().isInterrupted()) {
                Object[] job;
                try { job = handoff.take(); } catch (InterruptedException e) { break; }
                if (galleryMode) continue;
                Detector d = (Detector) job[0];
                Detector.Prepared pr = (Detector.Prepared) job[1];
                Detector.Outputs out = d.infer(pr);
                postExec.execute(() -> {
                    Detector.Result r = d.finish(pr, out);
                    Log.i("CoastEye", String.format("t%d frame %dx%d pre %.0f infer %.0f post %.0f ms dets %d (pipelined)",
                            threads, pr.src.getWidth(), pr.src.getHeight(), r.preMs, r.inferMs, r.postMs, r.dets.size()));
                    show(r, "Caméra en direct", true);
                });
            }
        }, "coasteye-infer");
        inferThread.start();
    }

    private void show(Detector.Result r, String mode, boolean live) {
        long now = System.nanoTime();
        if (live && lastFrameNs > 0) {
            float f = 1e9f / (now - lastFrameNs);
            fpsEma = fpsEma == 0 ? f : 0.9f * fpsEma + 0.1f * f;
        }
        lastFrameNs = live ? now : 0;
        float total = r.preMs + r.inferMs + r.postMs;   // latency of one frame (stages overlap in camera mode)
        StringBuilder c = new StringBuilder();
        StringBuilder js = new StringBuilder();
        int n = 0;
        for (Map.Entry<String, Integer> e : r.counts.entrySet()) {
            c.append(e.getKey()).append(": ").append(e.getValue()).append("   ");
            if (js.length() > 0) js.append(',');
            js.append('"').append(e.getKey()).append("\":").append(e.getValue());
            n += e.getValue();
        }
        String fps = live ? String.format("%.1f", fpsEma) : String.format("%.1f", 1000f / total);
        String text = "CoastEye · " + mode + " · 100% sur le téléphone, hors ligne\n"
                + "Modèle " + Math.round(r.inferMs) + " ms (" + threads + " threads" + (live ? (pipelined ? ", pipeline" : ", séquentiel") : "") + ") · total " + Math.round(total) + " ms · " + fps + " FPS\n"
                + "Déchets: " + n + (n > 0 ? "  →  " + c : "") + "\n"
                + (server != null && !ip.isEmpty() ? "PC: http://" + ip + ":" + PORT : "Web: pas de Wi-Fi");
        if (server != null) {
            String json = "{\"total\":" + n + ",\"counts\":{" + js + "},\"fps\":\"" + fps + "\",\"infer_ms\":" + Math.round(r.inferMs)
                    + ",\"total_ms\":" + Math.round(total) + ",\"mode\":\"" + mode + "\",\"model\":\"" + modelName + "\"}";
            server.publish(r.image, json);
        }
        runOnUiThread(() -> { view.setImageBitmap(r.image); info.setText(text); });
    }

    private static String wifiIp() {
        try {
            for (NetworkInterface ni : Collections.list(NetworkInterface.getNetworkInterfaces())) {
                if (!ni.isUp() || ni.isLoopback()) continue;
                for (InetAddress a : Collections.list(ni.getInetAddresses()))
                    if (a instanceof Inet4Address && !a.isLoopbackAddress()
                            && (ni.getName().startsWith("wlan") || ni.getName().startsWith("ap") || ni.getName().startsWith("swlan")))
                        return a.getHostAddress();
            }
        } catch (Exception ignored) { }
        return "";
    }

    @Override
    protected void onDestroy() {
        super.onDestroy();
        if (server != null) server.stop();
        worker.shutdown();
        camExec.shutdown();
        postExec.shutdown();
        if (inferThread != null) inferThread.interrupt();
    }
}
