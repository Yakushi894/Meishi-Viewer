package jp.muse.meishiviewer

import android.app.Activity
import android.content.Intent
import android.graphics.BitmapFactory
import android.net.Uri
import android.os.Bundle
import android.widget.Button
import android.widget.ImageView
import android.widget.TextView
import java.io.File

class DetailActivity : Activity() {
    private var showingBack = false
    private var card: Card? = null

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_detail)
        val id = intent.getLongExtra("card_id", -1)
        card = DbHelper(this).get(id)
        val c = card ?: return finish()
        val lines = listOf(
            "氏名" to c.name, "会社" to c.company, "部署" to c.department, "役職" to c.title,
            "電話" to c.tel, "携帯" to c.mobile, "メール" to c.email,
            "郵便番号" to c.zip, "住所" to c.address, "URL" to c.url, "メモ" to c.memo
        ).filter { it.second.isNotBlank() }.joinToString("\n") { "${it.first}：${it.second}" }
        findViewById<TextView>(R.id.detailText).text = lines
        showImage()
        findViewById<Button>(R.id.toggleImageButton).setOnClickListener {
            showingBack = !showingBack; showImage()
            (it as Button).text = if (showingBack) "表面を見る" else "裏面を見る"
        }
        findViewById<Button>(R.id.dialButton).setOnClickListener {
            val num = c.tel.ifBlank { c.mobile }
            if (num.isNotBlank()) startActivity(Intent(Intent.ACTION_DIAL, Uri.parse("tel:$num")))
        }
        findViewById<Button>(R.id.mailButton).setOnClickListener {
            if (c.email.isNotBlank()) startActivity(Intent(Intent.ACTION_SENDTO, Uri.parse("mailto:${c.email}")))
        }
        findViewById<Button>(R.id.mapButton).setOnClickListener {
            if (c.address.isNotBlank()) startActivity(Intent(Intent.ACTION_VIEW,
                Uri.parse("geo:0,0?q=${Uri.encode(c.address)}")))
        }
    }

    private fun showImage() {
        val c = card ?: return
        val path = if (showingBack) c.backPath else c.frontPath
        val img = findViewById<ImageView>(R.id.cardImage)
        if (path.isNotBlank() && File(path).exists()) {
            img.setImageBitmap(BitmapFactory.decodeFile(path))
        } else img.setImageBitmap(null)
    }
}
