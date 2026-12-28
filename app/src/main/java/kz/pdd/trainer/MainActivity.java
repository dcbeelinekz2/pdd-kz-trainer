package kz.pdd.trainer;

import android.app.Activity;
import android.os.Bundle;
import android.webkit.WebView;

public class MainActivity extends Activity {
    private WebView web;

    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        web = new WebView(this);
        web.getSettings().setJavaScriptEnabled(true);
        web.getSettings().setDomStorageEnabled(true);
        // увеличение щипком для страниц разметки
        web.getSettings().setBuiltInZoomControls(true);
        web.getSettings().setDisplayZoomControls(false);
        setContentView(web);
        web.loadUrl("file:///android_asset/index.html");
    }

    @Override
    public void onBackPressed() {
        // Внутри приложения «Назад» ведёт в меню, из меню — выход
        web.evaluateJavascript("V.v==='home'?false:(go('home'),true)", handled -> {
            if (!"true".equals(handled)) finish();
        });
    }
}
