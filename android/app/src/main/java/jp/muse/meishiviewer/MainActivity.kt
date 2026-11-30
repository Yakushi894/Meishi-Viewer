package jp.muse.meishiviewer

import android.app.Activity
import android.content.Intent
import android.os.Bundle
import android.text.Editable
import android.text.TextWatcher
import android.widget.ArrayAdapter
import android.widget.Button
import android.widget.EditText
import android.widget.ListView
import android.widget.TextView

class MainActivity : Activity() {
    private lateinit var db: DbHelper
    private var cards: List<Card> = emptyList()

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_main)
        db = DbHelper(this)
        findViewById<Button>(R.id.transferButton).setOnClickListener {
            startActivity(Intent(this, TransferActivity::class.java))
        }
        val list = findViewById<ListView>(R.id.cardList)
        list.setOnItemClickListener { _, _, pos, _ ->
            val intent = Intent(this, DetailActivity::class.java)
            intent.putExtra("card_id", cards[pos].id)
            startActivity(intent)
        }
        findViewById<EditText>(R.id.searchBox).addTextChangedListener(object : TextWatcher {
            override fun afterTextChanged(s: Editable?) { refresh(s?.toString() ?: "") }
            override fun beforeTextChanged(s: CharSequence?, a: Int, b: Int, c: Int) {}
            override fun onTextChanged(s: CharSequence?, a: Int, b: Int, c: Int) {}
        })
    }

    override fun onResume() { super.onResume(); refresh(findViewById<EditText>(R.id.searchBox).text.toString()) }

    private fun refresh(query: String) {
        cards = db.search(query.trim())
        findViewById<TextView>(R.id.countText).text = "${cards.size} 件"
        val labels = cards.map { c ->
            listOf(c.name, c.company).filter { it.isNotBlank() }.joinToString("　")
                .ifBlank { "(無題)" } + if (c.title.isNotBlank()) "（${c.title}）" else ""
        }
        findViewById<ListView>(R.id.cardList).adapter =
            ArrayAdapter(this, android.R.layout.simple_list_item_1, labels)
    }
}
