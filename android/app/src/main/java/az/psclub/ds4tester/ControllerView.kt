package az.psclub.ds4tester

import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.core.tween
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.drawscope.DrawScope
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.lerp
import androidx.compose.ui.text.TextMeasurer
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.drawText
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.rememberTextMeasurer

/**
 * DS4 pultunun canlı şəkli. Koordinatlar 1000×620 virtual sahədə verilir və ekran enine görə miqyaslanır.
 * Hər düymə basılanda rəngi animasiya ilə dəyişir; analoqlar və L2/R2 hamar hərəkət edir.
 */
@Composable
fun ControllerView(t: Tester, modifier: Modifier = Modifier) {
    val a = Ds4.KEYS.associateWith { k ->
        animateFloatAsState(if (t.state[k] == true) 1f else 0f, tween(140), label = k).value
    }
    val lx by animateFloatAsState(t.leftX, tween(60), label = "lx")
    val ly by animateFloatAsState(t.leftY, tween(60), label = "ly")
    val rx by animateFloatAsState(t.rightX, tween(60), label = "rx")
    val ry by animateFloatAsState(t.rightY, tween(60), label = "ry")
    val l2v by animateFloatAsState(t.l2, tween(80), label = "l2")
    val r2v by animateFloatAsState(t.r2, tween(80), label = "r2")
    val connected = t.device != null
    val tm = rememberTextMeasurer()

    Canvas(modifier.aspectRatio(1000f / 620f)) {
        val s = size.width / 1000f
        fun o(x: Float, y: Float) = Offset(x * s, y * s)
        fun sz(w: Float, h: Float) = Size(w * s, h * s)
        fun cr(r: Float) = CornerRadius(r * s)
        fun act(k: String) = a[k] ?: 0f

        // ---------- L2 / R2 göstəriciləri ----------
        fun gauge(x: Float, key: String, v: Float, name: String) {
            drawRoundRect(C.RECESS, o(x, 22f), sz(160f, 30f), cr(15f))
            val w = 160f * v.coerceIn(0f, 1f)
            if (w > 1f) drawRoundRect(lerp(C.ACCENT2, C.SUCCESS, act(key)), o(x, 22f), sz(w, 30f), cr(15f))
            label(tm, "$name ${(v * 100).toInt()}%", o(x + 80f, 37f), 17f * s, C.TEXT)
        }
        gauge(170f, "l2", l2v, "L2")
        gauge(670f, "r2", r2v, "R2")

        // ---------- L1 / R1 ----------
        drawRoundRect(lerp(C.KEY_EDGE, C.ACCENT, act("l1")), o(170f, 68f), sz(160f, 40f), cr(18f))
        label(tm, "L1", o(250f, 88f), 18f * s, C.TEXT)
        drawRoundRect(lerp(C.KEY_EDGE, C.ACCENT, act("r1")), o(670f, 68f), sz(160f, 40f), cr(18f))
        label(tm, "R1", o(750f, 88f), 18f * s, C.TEXT)

        // ---------- Gövdə ----------
        val e = 4f
        drawOval(C.BODY_EDGE, o(100f - e, 250f - e), sz(300f + 2 * e, 360f + 2 * e))
        drawOval(C.BODY_EDGE, o(600f - e, 250f - e), sz(300f + 2 * e, 360f + 2 * e))
        drawRoundRect(C.BODY_EDGE, o(120f - e, 115f - e), sz(760f + 2 * e, 340f + 2 * e), cr(120f))
        drawOval(C.BODY, o(100f, 250f), sz(300f, 360f))
        drawOval(C.BODY, o(600f, 250f), sz(300f, 360f))
        drawRoundRect(C.BODY, o(120f, 115f), sz(760f, 340f), cr(120f))

        // ---------- Touchpad + lightbar ----------
        drawRoundRect(lerp(C.RECESS, C.ACCENT.copy(alpha = 0.55f), act("touchpad")), o(380f, 130f), sz(240f, 160f), cr(22f))
        drawRoundRect(C.KEY_EDGE, o(380f, 130f), sz(240f, 160f), cr(22f), style = Stroke(2f * s))
        drawLine(
            if (connected) C.PS_BLUE else C.DIM, o(410f, 120f), o(590f, 120f),
            strokeWidth = 6f * s, cap = StrokeCap.Round,
        )
        label(tm, "TOUCHPAD", o(500f, 210f), 15f * s, C.DIM)

        // ---------- Share / Options ----------
        drawRoundRect(lerp(C.KEY, C.ACCENT, act("share")), o(330f, 160f), sz(26f, 50f), cr(13f))
        label(tm, "SHARE", o(343f, 145f), 13f * s, C.MUTED)
        drawRoundRect(lerp(C.KEY, C.ACCENT, act("options")), o(644f, 160f), sz(26f, 50f), cr(13f))
        label(tm, "OPTIONS", o(657f, 145f), 13f * s, C.MUTED)

        // ---------- D-pad ----------
        drawRoundRect(C.KEY, o(228f, 238f), sz(44f, 44f), cr(4f))
        val dp = listOf(
            Triple("dpadUp", o(228f, 190f), sz(44f, 52f)),
            Triple("dpadDown", o(228f, 278f), sz(44f, 52f)),
            Triple("dpadLeft", o(180f, 238f), sz(52f, 44f)),
            Triple("dpadRight", o(268f, 238f), sz(52f, 44f)),
        )
        for ((k, tl, size2) in dp) {
            drawRoundRect(lerp(C.KEY, C.ACCENT, act(k)), tl, size2, cr(8f))
            drawRoundRect(C.KEY_EDGE, tl, size2, cr(8f), style = Stroke(2f * s))
        }

        // ---------- Üz düymələri ----------
        val r = 30f
        faceButton(o(750f, 198f), r * s, C.TRIANGLE, act("triangle"), 's')
        faceButton(o(750f, 322f), r * s, C.CROSS, act("cross"), 'x')
        faceButton(o(688f, 260f), r * s, C.SQUARE, act("square"), 'q')
        faceButton(o(812f, 260f), r * s, C.CIRCLE, act("circle"), 'o')

        // ---------- PS ----------
        drawCircle(lerp(C.KEY, C.PS_BLUE, act("ps")), 24f * s, o(500f, 330f))
        drawCircle(C.KEY_EDGE, 24f * s, o(500f, 330f), style = Stroke(2f * s))
        label(tm, "PS", o(500f, 330f), 14f * s, C.TEXT)

        // ---------- Analoqlar ----------
        stick(o(380f, 385f), s, lx, ly, act("l3"))
        stick(o(620f, 385f), s, rx, ry, act("r3"))
    }
}

private fun DrawScope.label(tm: TextMeasurer, text: String, center: Offset, px: Float, color: Color) {
    val res = tm.measure(text, style = TextStyle(color = color, fontSize = px.toSp(), fontWeight = FontWeight.Bold))
    drawText(res, topLeft = Offset(center.x - res.size.width / 2f, center.y - res.size.height / 2f))
}

/** shape: 's' üçbucaq, 'x' xaç, 'q' kvadrat, 'o' dairə */
private fun DrawScope.faceButton(c: Offset, r: Float, color: Color, act: Float, shape: Char) {
    drawCircle(lerp(C.KEY, color.copy(alpha = 0.9f), act), r, c)
    drawCircle(lerp(C.KEY_EDGE, color, act), r, c, style = Stroke(r * 0.08f))
    val g = lerp(color, Color.White, act)
    val w = r * 0.12f
    val k = r * 0.45f
    when (shape) {
        's' -> {
            val p = Path().apply {
                moveTo(c.x, c.y - k)
                lineTo(c.x + k * 0.95f, c.y + k * 0.6f)
                lineTo(c.x - k * 0.95f, c.y + k * 0.6f)
                close()
            }
            drawPath(p, g, style = Stroke(w))
        }
        'x' -> {
            drawLine(g, Offset(c.x - k, c.y - k), Offset(c.x + k, c.y + k), w, StrokeCap.Round)
            drawLine(g, Offset(c.x - k, c.y + k), Offset(c.x + k, c.y - k), w, StrokeCap.Round)
        }
        'q' -> drawRect(g, Offset(c.x - k * 0.8f, c.y - k * 0.8f), Size(k * 1.6f, k * 1.6f), style = Stroke(w))
        else -> drawCircle(g, k * 0.9f, c, style = Stroke(w))
    }
}

private fun DrawScope.stick(c: Offset, s: Float, x: Float, y: Float, act: Float) {
    drawCircle(C.RECESS, 58f * s, c)
    drawCircle(C.KEY_EDGE, 58f * s, c, style = Stroke(2f * s))
    val k = Offset(c.x + x.coerceIn(-1f, 1f) * 26f * s, c.y + y.coerceIn(-1f, 1f) * 26f * s)
    drawCircle(lerp(C.KEY_EDGE, C.ACCENT, act), 36f * s, k)
    drawCircle(lerp(C.MUTED, Color.White, act).copy(alpha = 0.5f), 26f * s, k, style = Stroke(2.5f * s))
}
