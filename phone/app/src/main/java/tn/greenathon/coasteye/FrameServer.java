package tn.greenathon.coasteye;

import android.graphics.Bitmap;

import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;

import fi.iki.elonen.NanoHTTPD;

/**
 * Tiny web server inside the app: the model still runs on the phone, the PC browser only watches.
 *   /           page with the live annotated image and the counts
 *   /frame.jpg  latest annotated frame
 *   /stats      latest numbers as JSON
 */
public class FrameServer extends NanoHTTPD {
    private volatile Bitmap latest;
    private volatile String stats = "{}";
    private byte[] jpeg;
    private Bitmap jpegOf;
    public volatile long lastRequest;

    public FrameServer(int port) { super(port); }

    public void publish(Bitmap b, String json) { latest = b; stats = json; }

    public boolean watched() { return System.currentTimeMillis() - lastRequest < 3000; }

    @Override
    public Response serve(IHTTPSession s) {
        String uri = s.getUri();
        if (uri.startsWith("/frame")) {
            lastRequest = System.currentTimeMillis();
            byte[] b = encode();
            if (b == null) return newFixedLengthResponse(Response.Status.NO_CONTENT, "text/plain", "");
            Response r = newFixedLengthResponse(Response.Status.OK, "image/jpeg", new ByteArrayInputStream(b), b.length);
            r.addHeader("Cache-Control", "no-store");
            return r;
        }
        if (uri.startsWith("/stats")) {
            Response r = newFixedLengthResponse(Response.Status.OK, "application/json", stats);
            r.addHeader("Cache-Control", "no-store");
            return r;
        }
        return newFixedLengthResponse(Response.Status.OK, "text/html; charset=utf-8", PAGE);
    }

    private synchronized byte[] encode() {
        Bitmap b = latest;
        if (b == null) return null;
        if (b != jpegOf) {
            ByteArrayOutputStream o = new ByteArrayOutputStream();
            b.compress(Bitmap.CompressFormat.JPEG, 80, o);
            jpeg = o.toByteArray();
            jpegOf = b;
        }
        return jpeg;
    }

    private static final String PAGE = "<!doctype html><html><head><meta charset='utf-8'>"
            + "<meta name='viewport' content='width=device-width,initial-scale=1'><title>CoastEye</title><style>"
            + "body{margin:0;background:#0b1d2a;color:#e8f1f5;font-family:system-ui,sans-serif;display:flex;flex-wrap:wrap;gap:24px;padding:24px;box-sizing:border-box}"
            + "#v{max-height:88vh;max-width:65vw;border-radius:12px;box-shadow:0 4px 24px #0008}"
            + ".p{min-width:280px;flex:1}h1{margin:0 0 4px;font-size:32px}.sub{color:#7fb3c8;margin-bottom:20px}"
            + ".big{font-size:44px;font-weight:700}.k{color:#7fb3c8;font-size:14px;text-transform:uppercase;letter-spacing:.05em}"
            + ".row{display:flex;justify-content:space-between;padding:6px 0;border-bottom:1px solid #1e3a4c;font-size:20px}"
            + ".box{background:#12293a;border-radius:12px;padding:16px;margin-bottom:16px}</style></head><body>"
            + "<img id='v' src='/frame.jpg'><div class='p'><h1>CoastEye</h1>"
            + "<div class='sub'>Coastal litter segmentation &middot; computed 100% on the phone, offline</div>"
            + "<div class='box'><div class='k'>Objects in view</div><div class='big' id='n'>0</div><div id='c'></div></div>"
            + "<div class='box'><div class='k'>On-device speed</div><div class='big' id='f'>-</div><div id='t'></div></div>"
            + "<div class='box'><div class='k'>Model</div><div id='m'></div></div></div>"
            + "<script>const v=document.getElementById('v');"
            + "function next(){const i=new Image();i.onload=()=>{v.src=i.src;setTimeout(next,30)};i.onerror=()=>setTimeout(next,500);i.src='/frame.jpg?'+Date.now()}next();"
            + "async function st(){try{const s=await (await fetch('/stats')).json();"
            + "document.getElementById('n').textContent=s.total;"
            + "document.getElementById('c').innerHTML=Object.entries(s.counts||{}).map(([k,x])=>`<div class='row'><span>${k}</span><b>${x}</b></div>`).join('');"
            + "document.getElementById('f').textContent=s.fps+' FPS';"
            + "document.getElementById('t').textContent=`model ${s.infer_ms} ms · total ${s.total_ms} ms per image`;"
            + "document.getElementById('m').textContent=s.model;}catch(e){}setTimeout(st,300)}st();</script></body></html>";
}
