package io.github.sebastilan.glucosewatch

import android.app.Activity
import android.content.Intent
import android.os.Bundle
import android.provider.Settings
import android.widget.*

class MainActivity : Activity() {
    override fun onCreate(b: Bundle?) {
        super.onCreate(b)
        val p = getSharedPreferences("cfg", MODE_PRIVATE)
        val l = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL; setPadding(40, 60, 40, 40) }
        fun field(hint: String, key: String, def: String) = EditText(this).apply { this.hint = hint; setText(p.getString(key, def)) }.also { l.addView(it) }
        l.addView(TextView(this).apply { text = "只读你填的血糖 App 的通知文字,转给你自己的接收器。是提醒不是诊断,最终听专业医生。" })
        val url = field("接收器地址 如 http://电脑IP:8765/reading", "url", "")
        val tok = field("口令(电脑上 --显示口令 取得)", "token", "")
        val pkg = field("血糖 App 包名", "pkg", ListenerService.DEFAULT_PKG)
        l.addView(Button(this).apply { text = "保存"; setOnClickListener {
            p.edit().putString("url", url.text.toString().trim()).putString("token", tok.text.toString().trim()).putString("pkg", pkg.text.toString().trim()).apply()
            Toast.makeText(context, "已保存", Toast.LENGTH_SHORT).show() } })
        l.addView(Button(this).apply { text = "去开「通知使用权」(系统设置里由你自己打开)"; setOnClickListener {
            startActivity(Intent(Settings.ACTION_NOTIFICATION_LISTENER_SETTINGS)) } })
        setContentView(l)
    }
}
