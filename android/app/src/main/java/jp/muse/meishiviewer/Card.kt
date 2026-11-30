package jp.muse.meishiviewer

data class Card(
    val id: Long = 0,
    val name: String = "", val company: String = "", val department: String = "",
    val title: String = "", val tel: String = "", val mobile: String = "",
    val email: String = "", val zip: String = "", val address: String = "",
    val url: String = "", val memo: String = "",
    val frontFile: String = "", val backFile: String = "",
    val frontPath: String = "", val backPath: String = ""
)
