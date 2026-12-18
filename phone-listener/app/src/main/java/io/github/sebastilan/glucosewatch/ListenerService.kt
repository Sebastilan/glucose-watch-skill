// 只读指定血糖 App 的通知文字,取出 mmol/L(或 mg/dL 换算),POST 给你自己的接收器。
// 不登录任何账号、不碰厂商接口;只读通知栏上已经显示的文字。
package io.github.sebastilan.glucosewatch

import android.app.Notification
import android.service.notification.NotificationListenerService
import android.service.notification.StatusBarNotification
import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.URL
import java.util.concurrent.Executors

object Parse {
    private val MMOL = Regex("""(\d{1,2}(?:\.\d{1,2})?)\s*mmol""", RegexOption.IGNORE_CASE)
    private val MGDL = Regex("""(\d{2,3})\s*mg/dl""", RegexOption.IGNORE_CASE)
    fun reading(raw: String): Double? {
        val v = MMOL.find(raw)?.groupValues?.get(1)?.toDoubleOrNull()
            ?: MGDL.find(raw)?.groupValues?.get(1)?.toDoubleOrNull()?.let { Math.round(it / 18.0 * 10) / 10.0 }
        return v?.takeIf { it in 1.0..35.0 }
    }
}

class ListenerService : NotificationListenerService() {
    private val io = Executors.newSingleThreadExecutor()
    private var lastV = -1.0
    private var lastT = 0L

    override fun onNotificationPosted(sbn: StatusBarNotification) {
        val p = getSharedPreferences("cfg", MODE_PRIVATE)
        if (sbn.packageName != p.getString("pkg", DEFAULT_PKG)) return        // 只读你填的那个血糖 App
        val e = sbn.notification.extras
        val raw = listOf(Notification.EXTRA_TITLE, Notification.EXTRA_TEXT, Notification.EXTRA_BIG_TEXT)
            .mapNotNull { e.getCharSequence(it)?.toString() }.map { it.trim() }.filter { it.isNotEmpty() }.distinct().joinToString(" | ")
        val v = Parse.reading(raw) ?: return
        val t = sbn.postTime
        if (v == lastV && Math.abs(t - lastT) < 150_000) return              // 同值 2.5 分钟内是重发
        lastV = v; lastT = t
        val url = p.getString("url", "") ?: ""; val tok = p.getString("token", "") ?: ""
        if (url.isEmpty()) return
        io.execute { post(url, tok, JSONObject().put("t", t).put("mmol", v).put("raw", raw.take(160))) }
    }

    private fun post(url: String, tok: String, body: JSONObject) {
        repeat(3) {                                                          // 失败重试 3 次,仍失败就丢(本机时序不补历史)
            try {
                val c = URL(url).openConnection() as HttpURLConnection
                c.requestMethod = "POST"; c.doOutput = true; c.connectTimeout = 5000; c.readTimeout = 5000
                c.setRequestProperty("Content-Type", "application/json"); c.setRequestProperty("X-Token", tok)
                c.outputStream.use { it.write(body.toString().toByteArray()) }
                val ok = c.responseCode == 200; c.disconnect()
                if (ok) return
            } catch (_: Exception) {}
            Thread.sleep(3000)
        }
    }

    companion object { const val DEFAULT_PKG = "com.yuwell.cgm" }   // 安耐糖;可在界面里改
}
