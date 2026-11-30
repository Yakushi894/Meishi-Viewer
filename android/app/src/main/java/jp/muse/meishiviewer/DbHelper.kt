package jp.muse.meishiviewer

import android.content.ContentValues
import android.content.Context
import android.database.sqlite.SQLiteDatabase
import android.database.sqlite.SQLiteOpenHelper

class DbHelper(context: Context) : SQLiteOpenHelper(context, "meishi.db", null, 1) {
    override fun onCreate(db: SQLiteDatabase) {
        db.execSQL("""CREATE TABLE cards(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT, company TEXT, department TEXT, title TEXT,
            tel TEXT, mobile TEXT, email TEXT, zip TEXT, address TEXT,
            url TEXT, memo TEXT, front_file TEXT, back_file TEXT,
            front_path TEXT, back_path TEXT)""")
    }
    override fun onUpgrade(db: SQLiteDatabase, old: Int, new: Int) {
        db.execSQL("DROP TABLE IF EXISTS cards"); onCreate(db)
    }
    fun clearAll() { writableDatabase.delete("cards", null, null) }
    fun insert(c: Card): Long {
        val v = ContentValues().apply {
            put("name", c.name); put("company", c.company); put("department", c.department)
            put("title", c.title); put("tel", c.tel); put("mobile", c.mobile)
            put("email", c.email); put("zip", c.zip); put("address", c.address)
            put("url", c.url); put("memo", c.memo); put("front_file", c.frontFile)
            put("back_file", c.backFile); put("front_path", c.frontPath); put("back_path", c.backPath)
        }
        return writableDatabase.insert("cards", null, v)
    }
    fun search(query: String): List<Card> {
        val db = readableDatabase
        val cur = if (query.isBlank())
            db.query("cards", null, null, null, null, null, "company, name")
        else db.query("cards", null, "name LIKE ? OR company LIKE ?",
            arrayOf("%$query%", "%$query%"), null, null, "company, name")
        val out = mutableListOf<Card>()
        cur.use {
            while (it.moveToNext()) {
                fun s(col: String) = it.getString(it.getColumnIndexOrThrow(col)) ?: ""
                out.add(Card(it.getLong(it.getColumnIndexOrThrow("id")), s("name"), s("company"),
                    s("department"), s("title"), s("tel"), s("mobile"), s("email"), s("zip"),
                    s("address"), s("url"), s("memo"), s("front_file"), s("back_file"),
                    s("front_path"), s("back_path")))
            }
        }
        return out
    }
    fun get(id: Long): Card? = search("").firstOrNull { it.id == id }
}
