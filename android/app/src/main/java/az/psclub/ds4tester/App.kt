package az.psclub.ds4tester

import android.content.Intent
import android.provider.Settings
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.animation.core.LinearEasing
import androidx.compose.animation.core.RepeatMode
import androidx.compose.animation.core.animateFloat
import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.core.infiniteRepeatable
import androidx.compose.animation.core.rememberInfiniteTransition
import androidx.compose.animation.core.tween
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ColumnScope
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.safeDrawingPadding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.ScrollableTabRow
import androidx.compose.material3.Surface
import androidx.compose.material3.Tab
import androidx.compose.material3.Text
import androidx.compose.material3.darkColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlinx.coroutines.delay

// ---------- Tema (main.py-dakı class T) ----------
object C {
    val BG = Color(0xFF0A0E17)
    val SIDEBAR = Color(0xFF0D1220)
    val SURFACE = Color(0xFF121827)
    val SURFACE2 = Color(0xFF1A2235)
    val BORDER = Color(0xFF242F47)
    val TEXT = Color(0xFFE8ECF4)
    val MUTED = Color(0xFF8B95AB)
    val DIM = Color(0xFF56607A)
    val ACCENT = Color(0xFF6366F1)
    val ACCENT2 = Color(0xFF22D3EE)
    val SUCCESS = Color(0xFF22C55E)
    val DANGER = Color(0xFFEF4444)
    val WARNING = Color(0xFFF59E0B)
    val PS_BLUE = Color(0xFF2F6BFF)
    val TRIANGLE = Color(0xFF34D399)
    val CIRCLE = Color(0xFFF87171)
    val CROSS = Color(0xFF60A5FA)
    val SQUARE = Color(0xFFF472B6)
    val BODY = Color(0xFF1B2232)
    val BODY_EDGE = Color(0xFF2C3650)
    val RECESS = Color(0xFF161C2A)
    val KEY = Color(0xFF0F1420)
    val KEY_EDGE = Color(0xFF34415E)

    fun kind(k: String) = when (k) {
        "ok" -> SUCCESS
        "warn", "skip" -> WARNING
        "err", "problem", "fail" -> DANGER
        else -> MUTED
    }
}

private val PAGES = listOf(
    "◉" to "Bağlantı",
    "✛" to "Pult Yoxlama",
    "▶" to "Test",
    "≋" to "Vibrasiya",
    "▭" to "Batareya",
    "☰" to "Nəticələr",
    "⊞" to "Düymə Xəritəsi",
)

@Composable
fun App(t: Tester) {
    MaterialTheme(
        colorScheme = darkColorScheme(
            primary = C.ACCENT, onPrimary = Color.White,
            background = C.BG, onBackground = C.TEXT,
            surface = C.SURFACE, onSurface = C.TEXT,
            surfaceVariant = C.SURFACE2, onSurfaceVariant = C.MUTED,
            outline = C.BORDER,
        )
    ) {
        var page by remember { mutableIntStateOf(0) }

        LaunchedEffect(Unit) {
            while (true) {
                t.tick()
                delay(50)
            }
        }
        LaunchedEffect(t.finishedEvent) {
            if (t.finishedEvent > 0) {
                delay(900)
                page = 5
            }
        }

        Surface(Modifier.fillMaxSize(), color = C.BG) {
            Column(Modifier.fillMaxSize().safeDrawingPadding()) {
                Header(t)
                ScrollableTabRow(
                    selectedTabIndex = page,
                    containerColor = C.SIDEBAR,
                    contentColor = C.TEXT,
                    edgePadding = 8.dp,
                ) {
                    PAGES.forEachIndexed { i, (icon, title) ->
                        Tab(
                            selected = page == i,
                            onClick = { page = i },
                            text = { Text("$icon  $title", fontWeight = if (page == i) FontWeight.Bold else FontWeight.Normal) },
                            selectedContentColor = C.TEXT,
                            unselectedContentColor = C.MUTED,
                        )
                    }
                }
                Box(Modifier.weight(1f).fillMaxWidth()) {
                    when (page) {
                        0 -> ConnectPage(t)
                        1 -> ControllerPage(t)
                        2 -> TestPage(t)
                        3 -> VibrationPage(t)
                        4 -> BatteryPage(t)
                        5 -> ResultsPage(t) { page = 1 }
                        else -> MapPage(t)
                    }
                }
            }
        }
    }
}

// ==================== Ümumi komponentlər ====================
@Composable
private fun Header(t: Tester) {
    Row(
        Modifier.fillMaxWidth().background(C.SIDEBAR).padding(horizontal = 16.dp, vertical = 10.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Column(Modifier.weight(1f)) {
            Text("DualShock Pult Yoxlama", color = C.TEXT, fontWeight = FontWeight.Bold, fontSize = 17.sp)
            Text("PlayStation Klub", color = C.DIM, fontSize = 11.sp)
        }
        t.batteryPercent?.let { Pill("▮ $it%", batteryColor(it)) }
        Spacer(Modifier.width(6.dp))
        if (t.device != null) Pill("● Qoşulub", C.SUCCESS) else Pill("○ Qoşulmayıb", C.DANGER)
    }
}

@Composable
fun Pill(text: String, color: Color) {
    Text(
        text,
        color = color,
        fontSize = 12.sp,
        fontWeight = FontWeight.Bold,
        modifier = Modifier
            .clip(RoundedCornerShape(50))
            .background(color.copy(alpha = 0.14f))
            .border(1.dp, color.copy(alpha = 0.4f), RoundedCornerShape(50))
            .padding(horizontal = 10.dp, vertical = 4.dp),
    )
}

@Composable
private fun PageColumn(content: @Composable ColumnScope.() -> Unit) {
    Column(
        Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(14.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp),
        content = content,
    )
}

@Composable
private fun Panel(modifier: Modifier = Modifier, content: @Composable ColumnScope.() -> Unit) {
    val shape = RoundedCornerShape(16.dp)
    Column(
        modifier.fillMaxWidth().clip(shape).background(C.SURFACE).border(1.dp, C.BORDER, shape).padding(16.dp),
        verticalArrangement = Arrangement.spacedBy(8.dp),
        content = content,
    )
}

@Composable
private fun Title(text: String) = Text(text, color = C.TEXT, fontWeight = FontWeight.Bold, fontSize = 16.sp)

@Composable
private fun Hint(text: String, color: Color = C.MUTED) = Text(text, color = color, fontSize = 13.sp)

@Composable
private fun Btn(text: String, color: Color = C.ACCENT, modifier: Modifier = Modifier, onClick: () -> Unit) {
    Button(
        onClick = onClick,
        modifier = modifier,
        shape = RoundedCornerShape(12.dp),
        colors = ButtonDefaults.buttonColors(containerColor = color, contentColor = Color.White),
    ) { Text(text, fontWeight = FontWeight.SemiBold) }
}

@Composable
private fun GhostBtn(text: String, selected: Boolean = false, modifier: Modifier = Modifier, onClick: () -> Unit) {
    OutlinedButton(
        onClick = onClick,
        modifier = modifier,
        shape = RoundedCornerShape(12.dp),
        colors = ButtonDefaults.outlinedButtonColors(
            containerColor = if (selected) C.ACCENT.copy(alpha = 0.25f) else Color.Transparent,
            contentColor = C.TEXT,
        ),
    ) { Text(text) }
}

fun batteryColor(p: Int) = when {
    p <= 10 -> C.DANGER
    p < 25 -> C.WARNING
    else -> C.SUCCESS
}

// ==================== 0. Bağlantı ====================
@Composable
private fun ConnectPage(t: Tester) {
    val ctx = LocalContext.current
    val d = t.device
    val inf = rememberInfiniteTransition(label = "radar")
    val phase by inf.animateFloat(0f, 1f, infiniteRepeatable(tween(2200, easing = LinearEasing), RepeatMode.Restart), label = "p")

    PageColumn {
        Panel {
            Box(Modifier.fillMaxWidth().height(180.dp), contentAlignment = Alignment.Center) {
                Canvas(Modifier.size(170.dp)) {
                    val c = center
                    val maxR = size.minDimension / 2
                    val col = if (d != null) C.SUCCESS else C.ACCENT
                    if (d == null) {
                        for (i in 0 until 3) {
                            val p = (phase + i / 3f) % 1f
                            drawCircle(col.copy(alpha = (1f - p) * 0.6f), radius = maxR * (0.3f + 0.7f * p), center = c, style = Stroke(3.dp.toPx()))
                        }
                    } else {
                        drawCircle(col.copy(alpha = 0.15f), radius = maxR, center = c)
                        drawCircle(col.copy(alpha = 0.5f), radius = maxR, center = c, style = Stroke(3.dp.toPx()))
                    }
                    drawCircle(col, radius = maxR * 0.28f, center = c)
                }
                Text(if (d != null) "✓" else "?", color = Color.White, fontSize = 28.sp, fontWeight = FontWeight.Bold)
            }
            Text(
                if (d != null) "Pult qoşulub" else "Pult gözlənilir…",
                color = if (d != null) C.SUCCESS else C.TEXT,
                fontSize = 22.sp, fontWeight = FontWeight.Bold,
                modifier = Modifier.align(Alignment.CenterHorizontally),
            )
            if (d != null) {
                Hint(d.name, C.TEXT)
                Hint("Vendor: 0x%04X   Product: 0x%04X".format(d.vendorId, d.productId))
            }
        }
        Panel {
            Title("Necə qoşmalı")
            Hint("Bluetooth: pultda PS + Share düymələrini işıq sürətlə yanıb-sönənə qədər basıb saxlayın, sonra telefonun Bluetooth ayarlarında \"Wireless Controller\" seçin.")
            Hint("USB: pultu OTG adapter ilə telefona taxın.")
            Hint("Pult qoşulan kimi proqram onu avtomatik tapır.", C.DIM)
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                Btn("Bluetooth ayarları") { ctx.startActivity(Intent(Settings.ACTION_BLUETOOTH_SETTINGS)) }
                GhostBtn("Yenidən yoxla") { t.refreshDevice() }
            }
        }
    }
}

// ==================== 1. Pult Yoxlama ====================
@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun ControllerPage(t: Tester) {
    PageColumn {
        Panel {
            ControllerView(t, Modifier.fillMaxWidth())
        }
        Panel {
            Title("Analoqlar və triqerlər")
            Hint("Sol analoq: %.2f, %.2f — %s".format(t.leftX, t.leftY, Ds4.dirText(t.leftX, t.leftY)), C.TEXT)
            Hint("Sağ analoq: %.2f, %.2f — %s".format(t.rightX, t.rightY, Ds4.dirText(t.rightX, t.rightY)), C.TEXT)
            Hint("L2: %d%%    R2: %d%%".format((t.l2 * 100).toInt(), (t.r2 * 100).toInt()), C.TEXT)
        }
        Panel {
            Title("Basılan düymələr")
            val pressed = Ds4.KEYS.filter { t.state[it] == true }
            if (pressed.isEmpty()) Hint("Heç bir düymə basılmayıb.", C.DIM)
            FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                pressed.forEach { Pill(Ds4.NAMES.getValue(it), C.ACCENT2) }
            }
        }
        Panel {
            Title("Raw Data")
            Text(
                "Düymələr: " + (t.pressedCodes.joinToString("  ") { Ds4.keyName(it) }.ifEmpty { "—" }),
                color = C.MUTED, fontFamily = FontFamily.Monospace, fontSize = 12.sp,
            )
            Text("Oxlar: " + t.rawAxes.ifEmpty { "—" }, color = C.MUTED, fontFamily = FontFamily.Monospace, fontSize = 12.sp)
        }
    }
}

// ==================== 2. Test ====================
@Composable
private fun TestPage(t: Tester) {
    val total = Ds4.TEST_SEQUENCE.size
    PageColumn {
        Panel {
            Row(verticalAlignment = Alignment.CenterVertically) {
                CountdownRing(t)
                Spacer(Modifier.width(16.dp))
                Column(Modifier.weight(1f)) {
                    val counter: String
                    val label: String
                    val hint: String
                    var hintColor = C.MUTED
                    when {
                        t.testMode -> {
                            counter = "ADDIM ${t.testIndex + 1} / $total"
                            label = Ds4.TEST_SEQUENCE[t.testIndex.coerceAtMost(total - 1)].name
                            hint = "Bu düyməni basın"
                        }
                        t.testFinished -> {
                            counter = "TEST BİTDİ"
                            if (t.problems.isEmpty()) {
                                label = "Hamısı işləyir!"; hint = "Bütün testlər uğurla keçdi."; hintColor = C.SUCCESS
                            } else {
                                label = "${t.problems.size} problem"; hint = "Nəticələr səhifəsində detallara baxın."; hintColor = C.DANGER
                            }
                        }
                        else -> {
                            counter = "HAZIRKI ADDIM"
                            label = "Test başlamayıb"
                            hint = "Başlamaq üçün \"Testi başlat\" düyməsinə toxunun."
                        }
                    }
                    Text(counter, color = C.DIM, fontSize = 11.sp, fontWeight = FontWeight.Bold)
                    Text(label, color = C.TEXT, fontSize = 24.sp, fontWeight = FontWeight.Bold)
                    Hint(hint, hintColor)
                }
            }
            LinearProgressIndicator(
                progress = { if (t.testFinished && !t.testMode) 1f else t.testIndex / total.toFloat() },
                modifier = Modifier.fillMaxWidth().height(8.dp).clip(RoundedCornerShape(4.dp)),
                color = C.ACCENT, trackColor = C.SURFACE2, strokeCap = StrokeCap.Round,
            )
            Row(horizontalArrangement = Arrangement.spacedBy(5.dp)) {
                t.stepStatus.forEachIndexed { i, s ->
                    val col = when {
                        s == "ok" -> C.SUCCESS
                        s == "fail" -> C.DANGER
                        s == "skip" -> C.WARNING
                        t.testMode && i == t.testIndex -> C.ACCENT
                        else -> C.SURFACE2
                    }
                    Box(Modifier.size(12.dp).clip(CircleShape).background(col))
                }
            }
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                Btn(if (t.testMode || t.testFinished) "↻  Yenidən başlat" else "▶  Testi başlat", C.SUCCESS) { t.startTest() }
                GhostBtn("Bu elementi keç") { t.skipTest() }
            }
        }
        Panel {
            Title("Kalibrasiya")
            Hint("Düymə kodları fərqli olduqda: kalibrasiyanı başladın və göstərilən düymələri ardıcıl basın.")
            if (t.calibrating) {
                val key = Ds4.CALIBRATION_KEYS[t.calibrationIndex]
                Hint("${t.calibrationIndex + 1}/${Ds4.CALIBRATION_KEYS.size} — ${Ds4.NAMES[key]} düyməsini basın", C.WARNING)
            } else {
                Hint("Kalibrasiya başlanmayıb.", C.DIM)
            }
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                if (t.calibrating) Btn("Dayandır", C.DANGER) { t.stopCalibration() }
                else Btn("Kalibrasiyanı başlat", C.WARNING) { t.startCalibration() }
                GhostBtn("Standart sxemə qayıt") { t.resetMapping() }
            }
        }
    }
}

@Composable
private fun CountdownRing(t: Tester) {
    val rem = if (t.testMode)
        ((Ds4.TEST_TIMEOUT_MS - (t.now - t.testStartedAt)).coerceIn(0L, Ds4.TEST_TIMEOUT_MS)).toFloat() / Ds4.TEST_TIMEOUT_MS
    else if (t.testFinished) 1f else 0f
    val col = when {
        t.testFinished && !t.testMode -> C.SUCCESS
        rem < 0.3f -> C.DANGER
        else -> C.ACCENT
    }
    Box(Modifier.size(110.dp), contentAlignment = Alignment.Center) {
        Canvas(Modifier.size(110.dp)) {
            val w = 9.dp.toPx()
            val tl = Offset(w / 2, w / 2)
            val sz = Size(size.width - w, size.height - w)
            drawArc(C.SURFACE2, 0f, 360f, false, tl, sz, style = Stroke(w))
            drawArc(col, -90f, 360f * rem, false, tl, sz, style = Stroke(w, cap = StrokeCap.Round))
        }
        Column(horizontalAlignment = Alignment.CenterHorizontally) {
            val txt = when {
                t.testMode -> "%.1f".format(rem * Ds4.TEST_TIMEOUT_MS / 1000f)
                t.testFinished -> "✓"
                else -> "—"
            }
            Text(txt, color = C.TEXT, fontSize = 22.sp, fontWeight = FontWeight.Bold)
            if (t.testMode) Text("saniyə", color = C.MUTED, fontSize = 10.sp)
        }
    }
}

// ==================== 3. Vibrasiya ====================
@Composable
private fun VibrationPage(t: Tester) {
    PageColumn {
        Panel {
            Title("Pultun vibrasiyasını yoxlayın")
            Hint("Düyməni basın və pultun titrədiyini əlinizlə hiss edin.")
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                Btn("Qısa (200ms)") { t.rumble(200, 255, "Qısa") }
                Btn("Uzun (800ms)") { t.rumble(800, 210, "Uzun") }
            }
            Btn("Dayandır", C.DANGER) { t.stopRumble() }
            if (t.vibStatus.text.isNotEmpty()) Hint(t.vibStatus.text, C.kind(t.vibStatus.kind))
            Hint("Qeyd: pult vibrasiyası Android 12 və daha yeni versiyalarda ən yaxşı işləyir.", C.DIM)
        }
    }
}

// ==================== 4. Batareya ====================
@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun BatteryPage(t: Tester) {
    val pct = t.batteryPercent
    val level by animateFloatAsState((pct ?: 0) / 100f, tween(600), label = "bat")
    PageColumn {
        Panel {
            Box(Modifier.fillMaxWidth().height(120.dp), contentAlignment = Alignment.Center) {
                Canvas(Modifier.size(width = 200.dp, height = 90.dp)) {
                    val stroke = 4.dp.toPx()
                    val capW = 12.dp.toPx()
                    val bodyW = size.width - capW
                    val r = androidx.compose.ui.geometry.CornerRadius(14.dp.toPx())
                    drawRoundRect(C.BORDER, Offset.Zero, Size(bodyW, size.height), r, style = Stroke(stroke))
                    drawRoundRect(C.BORDER, Offset(bodyW + 2.dp.toPx(), size.height * 0.3f), Size(capW - 2.dp.toPx(), size.height * 0.4f), androidx.compose.ui.geometry.CornerRadius(4.dp.toPx()))
                    val pad = 8.dp.toPx()
                    val innerW = (bodyW - 2 * pad) * level
                    if (innerW > 0f) drawRoundRect(batteryColor(pct ?: 0), Offset(pad, pad), Size(innerW, size.height - 2 * pad), androidx.compose.ui.geometry.CornerRadius(8.dp.toPx()))
                }
                Text(if (pct != null) "$pct%" else "--%", color = C.TEXT, fontSize = 28.sp, fontWeight = FontWeight.Bold)
            }
            val auto = t.autoBattery
            if (auto != null) {
                Hint("Avtomatik oxundu" + if (t.autoCharging) " — şarj olunur" else "", C.SUCCESS)
            } else {
                Hint("Pultun batareyası avtomatik oxunmadı (Android 12+ lazımdır və hər pult göndərmir) — klub dəftəri üçün əl ilə qeyd edin.")
            }
            pct?.let {
                val msg = when {
                    it == 0 -> "Batareya kritik səviyyədədir — pultu dərhal şarj edin."
                    it < 25 -> "Batareya azdır, şarja qoyun."
                    else -> "Batareya səviyyəsi normaldır."
                }
                Text(msg, color = batteryColor(it), fontWeight = FontWeight.Bold, fontSize = 14.sp)
            }
        }
        Panel {
            Title("Batareya səviyyəsini seçin (əl ilə)")
            FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                listOf(100, 75, 50, 25, 10, 0).forEach { v ->
                    GhostBtn("$v%", selected = t.manualBattery == v) { t.manualBattery = v }
                }
            }
        }
    }
}

// ==================== 5. Nəticələr ====================
@Composable
private fun ResultsPage(t: Tester, goToController: () -> Unit) {
    val ctx = LocalContext.current
    var tab by remember { mutableIntStateOf(0) }
    val saveLauncher = rememberLauncherForActivityResult(ActivityResultContracts.CreateDocument("text/plain")) { uri ->
        if (uri != null) {
            try {
                ctx.contentResolver.openOutputStream(uri)?.use { it.write(t.exportText().toByteArray(Charsets.UTF_8)) }
                android.widget.Toast.makeText(ctx, "Nəticə fayla yadda saxlandı", android.widget.Toast.LENGTH_SHORT).show()
            } catch (e: Exception) {
                android.widget.Toast.makeText(ctx, "Saxlama xətası: ${e.message}", android.widget.Toast.LENGTH_LONG).show()
            }
        }
    }

    PageColumn {
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            Stat("İŞLƏYƏN", t.working.size, C.SUCCESS, Modifier.weight(1f))
            Stat("PROBLEM", t.problems.size, C.DANGER, Modifier.weight(1f))
            Stat("CƏMİ", t.all.size, C.ACCENT, Modifier.weight(1f))
        }
        Panel {
            Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                listOf("Problemlər", "İşləyənlər", "Hamısı").forEachIndexed { i, name ->
                    GhostBtn(name, selected = tab == i) { tab = i }
                }
            }
            val rows = when (tab) {
                0 -> t.problems
                1 -> t.working
                else -> t.all
            }
            if (rows.isEmpty()) {
                Hint(
                    when {
                        tab == 0 && t.testFinished -> "✓  Heç bir problem tapılmadı! Pult tam işləkdir."
                        else -> "Hələ nəticə yoxdur — əvvəlcə testi keçirin."
                    },
                    if (tab == 0 && t.testFinished) C.SUCCESS else C.DIM,
                )
            }
            rows.forEach { r ->
                Row(
                    Modifier.fillMaxWidth().clip(RoundedCornerShape(10.dp)).background(C.SURFACE2).padding(10.dp),
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    Box(Modifier.size(10.dp).clip(CircleShape).background(C.kind(r.kind)))
                    Spacer(Modifier.width(10.dp))
                    Column(Modifier.weight(1f)) {
                        Text(r.name, color = C.TEXT, fontWeight = FontWeight.SemiBold, fontSize = 14.sp)
                        Text(r.note, color = C.MUTED, fontSize = 12.sp)
                    }
                    Text(r.status, color = C.kind(r.kind), fontSize = 12.sp, fontWeight = FontWeight.Bold)
                }
            }
        }
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            Btn("TXT saxla", C.SUCCESS) { saveLauncher.launch(t.exportFileName()) }
            Btn("Paylaş") {
                val send = Intent(Intent.ACTION_SEND).apply {
                    type = "text/plain"
                    putExtra(Intent.EXTRA_SUBJECT, "DualShock Pult Yoxlama Nəticəsi")
                    putExtra(Intent.EXTRA_TEXT, t.exportText())
                }
                ctx.startActivity(Intent.createChooser(send, "Nəticəni paylaş"))
            }
        }
        GhostBtn("Hər şeyi sıfırla") {
            t.resetAll()
            goToController()
        }
    }
}

@Composable
private fun Stat(label: String, n: Int, color: Color, modifier: Modifier) {
    val shape = RoundedCornerShape(14.dp)
    Column(modifier.clip(shape).background(C.SURFACE).border(1.dp, C.BORDER, shape).padding(12.dp)) {
        Text(label, color = C.DIM, fontSize = 10.sp, fontWeight = FontWeight.Bold)
        Text("$n", color = color, fontSize = 26.sp, fontWeight = FontWeight.Bold)
    }
}

// ==================== 6. Düymə Xəritəsi ====================
@Composable
private fun MapPage(t: Tester) {
    PageColumn {
        Panel {
            Title("Düymə xəritəsi")
            Hint("Sıraya toxunun, sonra pultda həmin düyməni basın — yeni kod avtomatik yadda saxlanılır. Kodları \"Pult Yoxlama\" səhifəsindəki Raw Data panelində görə bilərsiniz.")
            Hint("D-pad adətən düymə yox, HAT oxu kimi gəlir — bu halda xəritəyə ehtiyac yoxdur, avtomatik işləyir.", C.DIM)
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                Btn("DS4 Standart") { t.resetMapping() }
                if (t.calibrating) Btn("Dayandır", C.DANGER) { t.stopCalibration() }
                else Btn("Kalibrasiya", C.WARNING) { t.startCalibration() }
            }
            if (t.calibrating) {
                val key = Ds4.CALIBRATION_KEYS[t.calibrationIndex]
                Hint("${t.calibrationIndex + 1}/${Ds4.CALIBRATION_KEYS.size} — ${Ds4.NAMES[key]} düyməsini basın", C.WARNING)
            }
        }
        Panel {
            Ds4.KEYS.forEach { key ->
                val listening = t.mapListening == key
                val code = t.activeMap[key] ?: -1
                Row(
                    Modifier
                        .fillMaxWidth()
                        .clip(RoundedCornerShape(10.dp))
                        .background(if (listening) C.WARNING.copy(alpha = 0.18f) else C.SURFACE2)
                        .clickable { t.mapListening = if (listening) null else key }
                        .padding(horizontal = 12.dp, vertical = 10.dp),
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    Text(Ds4.NAMES.getValue(key), color = C.TEXT, modifier = Modifier.weight(1f), fontSize = 14.sp)
                    if (listening) {
                        Text("Pultda basın…", color = C.WARNING, fontSize = 13.sp, fontWeight = FontWeight.Bold)
                    } else {
                        Text(
                            Ds4.keyName(code),
                            color = if (code == Ds4.DEFAULT_MAP[key]) C.MUTED else C.ACCENT2,
                            fontFamily = FontFamily.Monospace, fontSize = 12.sp,
                        )
                    }
                }
            }
        }
    }
}
