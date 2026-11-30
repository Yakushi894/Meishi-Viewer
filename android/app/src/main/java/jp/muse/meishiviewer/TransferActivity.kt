package jp.muse.meishiviewer

import android.app.Activity
import android.os.Bundle
import android.widget.Button
import android.widget.EditText
import android.widget.TextView
import org.json.JSONArray
import org.json.JSONObject
import java.io.File
import java.io.FileOutputStream
import java.net.HttpURLConnection
import java.net.URL
import java.net.URLEncoder
import kotlin.concurrent.thread

/**
 * Transfer protocol (corrected):
 *  - Manifest: GET <base>/package.json
 *  - Front image: GET <base>/images/fore/<front filename>
 *  - Back image:  GET <base>/images/back/<back filename>
 * Front and back may share the same filename (e.g. Fore/0001.jpg and
 * Back/0001.jpg), so a flat /images/<filename> path must NEVER be used.
 * Images are also stored locally in side-specific subfolders (images/fore, images/back).
 */
class TransferActivity : Activity() {
    private lateinit var status: TextView

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_transfer)
        status = findViewById(R.id.statusText)
        val box = findViewById<EditText>(R.id.serverBox)
        box.setText(getPreferences(MODE_PRIVATE).getString("server", ""))
        findViewById<Button>(R.id.downloadButton).setOnClickListener {
            val base = normalizeBase(box.text.toString())
            if (base == null) { status.text = "アドレスを入力してください"; return@setOnClickListener }
            getPreferences(MODE_PRIVATE).edit().putString("server", box.text.toString()).apply()
            status.text = "ダウンロード中…"
            thread { runDownload(base) }
        }
    }

    private fun normalizeBase(raw: String): String? {
        var s = raw.trim().trimEnd('/')
        if (s.isEmpty()) return null
        if (!s.startsWith("http://") && !s.startsWith("https://")) s = "http://$s"
        return s
    }

    private fun getText(url: String): String {
        val conn = URL(url).openConnection() as HttpURLConnection
        conn.connectTimeout = 15000; conn.readTimeout = 60000
        return conn.inputStream.bufferedReader(Charsets.UTF_8).use { it.readText() }
    }

    private fun downloadTo(url: String, dest: File) {
        dest.parentFile?.mkdirs()
        val conn = URL(url).openConnection() as HttpURLConnection
        conn.connectTimeout = 15000; conn.readTimeout = 60000
        conn.inputStream.use { input -> FileOutputStream(dest).use { input.copyTo(it) } }
    }

    private fun optAny(o: JSONObject, vararg keys: String): String {
        for (k in keys) if (o.has(k) && !o.isNull(k)) {
            val v = o.optString(k, ""); if (v.isNotBlank()) return v
        }
        return ""
    }

    private fun runDownload(base: String) {
        try {
            val manifest = getText("$base/package.json")
            // Accept either a bare array or {"cards":[...]}
            val arr: JSONArray = if (manifest.trimStart().startsWith("{"))
                JSONObject(manifest).optJSONArray("cards") ?: JSONArray() else JSONArray(manifest)

            // mode=overwrite: clear existing cards and images first.
            // TODO: additive merge mode (dedupe by name+company+tel) not yet implemented.
            val db = DbHelper(this)
            db.clearAll()
            File(filesDir, "images").deleteRecursively()

            var ok = 0
            for (i in 0 until arr.length()) {
                val o = arr.getJSONObject(i)
                val frontFile = optAny(o, "front_image", "frontImage", "front", "image_front")
                val backFile = optAny(o, "back_image", "backImage", "back", "image_back")
                var frontPath = ""; var backPath = ""
                if (frontFile.isNotBlank()) {
                    val dest = File(File(filesDir, "images/fore"), File(frontFile).name)
                    downloadTo("$base/images/fore/${encodeSegment(frontFile)}", dest)
                    frontPath = dest.absolutePath
                }
                if (backFile.isNotBlank()) {
                    val dest = File(File(filesDir, "images/back"), File(backFile).name)
                    downloadTo("$base/images/back/${encodeSegment(backFile)}", dest)
                    backPath = dest.absolutePath
                }
                db.insert(Card(
                    name = optAny(o, "name"), company = optAny(o, "company"),
                    department = optAny(o, "department"), title = optAny(o, "title"),
                    tel = optAny(o, "tel", "phone"), mobile = optAny(o, "mobile", "cellular"),
                    email = optAny(o, "email", "mail"), zip = optAny(o, "zip", "postal_code"),
                    address = optAny(o, "address"), url = optAny(o, "url", "website"),
                    memo = optAny(o, "memo", "note"),
                    frontFile = frontFile, backFile = backFile,
                    frontPath = frontPath, backPath = backPath))
                ok++
                val done = ok
                runOnUiThread { status.text = "ダウンロード中… $done / ${arr.length()} 件" }
            }
            runOnUiThread { status.text = "完了：$ok 件を取り込みました（オフラインで閲覧できます）" }
        } catch (e: Exception) {
            runOnUiThread { status.text = "失敗：${e.message}" }
        }
    }

    private fun encodeSegment(name: String): String =
        URLEncoder.encode(File(name).name, "UTF-8").replace("+", "%20")
}
