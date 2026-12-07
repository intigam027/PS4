package az.psclub.ds4tester

import android.content.Context
import android.hardware.BatteryState
import android.os.Build
import android.os.CombinedVibration
import android.os.SystemClock
import android.os.VibrationEffect
import android.view.InputDevice
import android.view.KeyEvent
import android.view.MotionEvent
import android.widget.Toast
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableFloatStateOf
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableLongStateOf
import androidx.compose.runtime.mutableStateListOf
import androidx.compose.runtime.mutableStateMapOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale
import kotlin.math.abs
import kotlin.math.max

data class Step(val id: String, val name: String)

/** kind: "ok", "problem" və ya "skip" */
data class ResultRow(val name: String, val status: String, val note: String, val kind: String)

/** Status mesajı + rəng növü ("ok", "warn", "err", "muted") */
data class Status(val text: String, val kind: String)

object Ds4 {
    // ---------- Konfiqurasiya (main.py ilə eyni) ----------
    const val DEADZONE = 0.15f
    const val TRIGGER_THRESHOLD = 0.15f
    const val TEST_TIMEOUT_MS = 5000L

    val KEYS = listOf(
        "cross", "circle", "square", "triangle",
        "l1", "r1", "l2", "r2",
        "share", "options", "l3", "r3",
        "dpadUp", "dpadDown", "dpadLeft", "dpadRight",
        "ps", "touchpad",
    )

    val NAMES = mapOf(
        "cross" to "× Cross", "circle" to "○ Circle", "square" to "□ Square", "triangle" to "△ Triangle",
        "l1" to "L1", "r1" to "R1", "l2" to "L2 Triqer", "r2" to "R2 Triqer",
        "share" to "Share", "options" to "Options", "l3" to "L3 (Sol Analog Bas)", "r3" to "R3 (Sağ Analog Bas)",
        "dpadUp" to "D-Pad Yuxarı", "dpadDown" to "D-Pad Aşağı", "dpadLeft" to "D-Pad Sola", "dpadRight" to "D-Pad Sağa",
        "ps" to "PS", "touchpad" to "Touchpad",
    )

    val TEST_SEQUENCE = listOf(
        "cross", "circle", "square", "triangle", "l1", "r1", "l2", "r2",
        "l3", "r3", "share", "options", "dpadUp", "dpadDown", "dpadLeft", "dpadRight",
    ).map { Step(it, NAMES.getValue(it)) }

    val CALIBRATION_KEYS = listOf(
        "cross", "circle", "square", "triangle", "l1", "r1", "l2", "r2", "l3", "r3",
        "share", "options", "dpadUp", "dpadDown", "dpadLeft", "dpadRight",
    )

    val DPAD_KEYS = listOf("dpadUp", "dpadDown", "dpadLeft", "dpadRight")

    /**
     * Android-in DS4 üçün standart düymə kodları (KeyEvent.KEYCODE_*).
     * D-pad çox vaxt düymə yox, HAT oxu kimi gəlir — process() bunu ayrıca nəzərə alır.
     */
    val DEFAULT_MAP = mapOf(
        "cross" to KeyEvent.KEYCODE_BUTTON_A,
        "circle" to KeyEvent.KEYCODE_BUTTON_B,
        "square" to KeyEvent.KEYCODE_BUTTON_X,
        "triangle" to KeyEvent.KEYCODE_BUTTON_Y,
        "l1" to KeyEvent.KEYCODE_BUTTON_L1,
        "r1" to KeyEvent.KEYCODE_BUTTON_R1,
        "l2" to KeyEvent.KEYCODE_BUTTON_L2,
        "r2" to KeyEvent.KEYCODE_BUTTON_R2,
        "share" to KeyEvent.KEYCODE_BUTTON_SELECT,
        "options" to KeyEvent.KEYCODE_BUTTON_START,
        "l3" to KeyEvent.KEYCODE_BUTTON_THUMBL,
        "r3" to KeyEvent.KEYCODE_BUTTON_THUMBR,
        "dpadUp" to KeyEvent.KEYCODE_DPAD_UP,
        "dpadDown" to KeyEvent.KEYCODE_DPAD_DOWN,
        "dpadLeft" to KeyEvent.KEYCODE_DPAD_LEFT,
        "dpadRight" to KeyEvent.KEYCODE_DPAD_RIGHT,
        "ps" to KeyEvent.KEYCODE_BUTTON_MODE,
        "touchpad" to KeyEvent.KEYCODE_BUTTON_1,
    )

    fun keyName(code: Int): String =
        if (code < 0) "—" else KeyEvent.keyCodeToString(code).removePrefix("KEYCODE_")

    fun isGamepad(d: InputDevice): Boolean {
        if (d.isVirtual) return false
        val s = d.sources
        return (s and InputDevice.SOURCE_GAMEPAD) == InputDevice.SOURCE_GAMEPAD ||
            (s and InputDevice.SOURCE_JOYSTICK) == InputDevice.SOURCE_JOYSTICK
    }

    fun dirText(x: Float, y: Float): String {
        val parts = mutableListOf<String>()
        if (y < -DEADZONE) parts.add("yuxarı") else if (y > DEADZONE) parts.add("aşağı")
        if (x < -DEADZONE) parts.add("sola") else if (x > DEADZONE) parts.add("sağa")
        return if (parts.isEmpty()) "mərkəzdə" else parts.joinToString(" + ") + " sürülür"
    }
}

/**
 * Bütün məntiq: giriş, vəziyyət, test, kalibrasiya, vibrasiya, batareya.
 * main.py-dakı DualShockTester-in Android qarşılığı. Bütün çağırışlar əsas (UI) axında olur.
 */
class Tester(private val context: Context) {
    private val prefs = context.getSharedPreferences("ds4", Context.MODE_PRIVATE)

    // ---------- Bağlantı ----------
    var device by mutableStateOf<InputDevice?>(null)
        private set

    // ---------- Giriş vəziyyəti ----------
    val state = mutableStateMapOf<String, Boolean>().apply { Ds4.KEYS.forEach { put(it, false) } }
    val activeMap = mutableStateMapOf<String, Int>().apply { putAll(Ds4.DEFAULT_MAP) }
    val pressedCodes = mutableStateListOf<Int>()
    var rawAxes by mutableStateOf("")
        private set

    var leftX by mutableFloatStateOf(0f)
        private set
    var leftY by mutableFloatStateOf(0f)
        private set
    var rightX by mutableFloatStateOf(0f)
        private set
    var rightY by mutableFloatStateOf(0f)
        private set
    var l2 by mutableFloatStateOf(0f)
        private set
    var r2 by mutableFloatStateOf(0f)
        private set
    private var hatX = 0f
    private var hatY = 0f

    // ---------- Test ----------
    var testMode by mutableStateOf(false)
        private set
    var testFinished by mutableStateOf(false)
        private set
    var testIndex by mutableIntStateOf(0)
        private set
    var testStartedAt by mutableLongStateOf(0L)
        private set
    var now by mutableLongStateOf(0L)
        private set
    val stepStatus = mutableStateListOf<String>().apply { repeat(Ds4.TEST_SEQUENCE.size) { add("pending") } }
    val working = mutableStateListOf<ResultRow>()
    val problems = mutableStateListOf<ResultRow>()
    val all = mutableStateListOf<ResultRow>()

    /** Test bitəndə artır — UI nəticələr səhifəsinə keçir. */
    var finishedEvent by mutableIntStateOf(0)
        private set

    // ---------- Kalibrasiya / xəritə ----------
    var calibrating by mutableStateOf(false)
        private set
    var calibrationIndex by mutableIntStateOf(0)
        private set
    private var hatHeld = false

    /** Xəritə səhifəsində təyin edilməyi gözləyən məntiqi düymə. */
    var mapListening by mutableStateOf<String?>(null)

    // ---------- Vibrasiya / batareya ----------
    var vibStatus by mutableStateOf(Status("", "muted"))
        private set
    var manualBattery by mutableStateOf<Int?>(null)
    var autoBattery by mutableStateOf<Float?>(null)
        private set
    var autoCharging by mutableStateOf(false)
        private set
    private var lastBatteryRead = 0L

    init {
        loadMapping()
        refreshDevice(silent = true)
    }

    private fun toast(msg: String) = Toast.makeText(context, msg, Toast.LENGTH_SHORT).show()

    // ==================== Bağlantı ====================
    fun refreshDevice(silent: Boolean = false) {
        val found = InputDevice.getDeviceIds().asSequence()
            .mapNotNull { InputDevice.getDevice(it) }
            .firstOrNull { Ds4.isGamepad(it) }
        val old = device
        device = found
        if (found == null && old != null) {
            clearInput()
            if (!silent) toast("Pult ayrıldı")
        } else if (found != null && old?.id != found.id && !silent) {
            toast("Pult qoşuldu: ${found.name}")
        }
        readBattery(force = true)
    }

    private fun adopt(d: InputDevice?) {
        if (device == null && d != null && Ds4.isGamepad(d)) {
            device = d
            readBattery(force = true)
        }
    }

    private fun clearInput() {
        pressedCodes.clear()
        leftX = 0f; leftY = 0f; rightX = 0f; rightY = 0f; l2 = 0f; r2 = 0f
        hatX = 0f; hatY = 0f
        rawAxes = ""
        Ds4.KEYS.forEach { state[it] = false }
    }

    // ==================== Giriş ====================
    fun onKey(code: Int, down: Boolean, dev: InputDevice?) {
        adopt(dev)
        if (down) {
            if (code !in pressedCodes) pressedCodes.add(code)
            mapListening?.let { key ->
                activeMap[key] = code
                mapListening = null
                saveMapping()
                toast("${Ds4.NAMES[key]} → ${Ds4.keyName(code)}")
                process()
                return
            }
            if (calibrating) {
                activeMap[Ds4.CALIBRATION_KEYS[calibrationIndex]] = code
                advanceCalibration()
                process()
                return
            }
        } else {
            pressedCodes.remove(code)
        }
        process()
    }

    fun onMotion(ev: MotionEvent) {
        adopt(ev.device)
        leftX = ev.getAxisValue(MotionEvent.AXIS_X)
        leftY = ev.getAxisValue(MotionEvent.AXIS_Y)
        rightX = ev.getAxisValue(MotionEvent.AXIS_Z)
        rightY = ev.getAxisValue(MotionEvent.AXIS_RZ)
        l2 = max(ev.getAxisValue(MotionEvent.AXIS_LTRIGGER), ev.getAxisValue(MotionEvent.AXIS_BRAKE))
        r2 = max(ev.getAxisValue(MotionEvent.AXIS_RTRIGGER), ev.getAxisValue(MotionEvent.AXIS_GAS))
        hatX = ev.getAxisValue(MotionEvent.AXIS_HAT_X)
        hatY = ev.getAxisValue(MotionEvent.AXIS_HAT_Y)

        val ranges = ev.device?.motionRanges.orEmpty()
        rawAxes = ranges.map { it.axis }.distinct().mapNotNull { axis ->
            val v = ev.getAxisValue(axis)
            if (abs(v) > Ds4.DEADZONE) "${MotionEvent.axisToString(axis).removePrefix("AXIS_")}:%.2f".format(v) else null
        }.joinToString("  ")

        if (calibrating) calibrateHat()
        process()
    }

    /** main.py process_inputs: xam kodları məntiqi state-ə çevirir. */
    private fun process() {
        for (key in Ds4.KEYS) {
            val code = activeMap[key] ?: -1
            var p = code >= 0 && code in pressedCodes
            if (key == "l2") p = p || l2 > Ds4.TRIGGER_THRESHOLD
            if (key == "r2") p = p || r2 > Ds4.TRIGGER_THRESHOLD
            if (state[key] != p) state[key] = p
        }
        // D-pad: xəritədəki düymələr basılmayıbsa HAT oxundan oxu (Android: yuxarı = -1)
        if (Ds4.DPAD_KEYS.none { state[it] == true }) {
            state["dpadUp"] = hatY < -0.5f
            state["dpadDown"] = hatY > 0.5f
            state["dpadLeft"] = hatX < -0.5f
            state["dpadRight"] = hatX > 0.5f
        }
        if (testMode && !calibrating) checkTestStep()
    }

    /** UI hər ~50 ms çağırır: geri sayım, vaxt bitməsi, batareya. */
    fun tick() {
        now = SystemClock.uptimeMillis()
        if (testMode && !calibrating) checkTestStep()
        readBattery()
    }

    // ==================== Kalibrasiya ====================
    fun startCalibration() {
        if (device == null) { toast("Əvvəlcə pultu qoşun"); return }
        mapListening = null
        calibrating = true
        calibrationIndex = 0
        hatHeld = false
        toast("Kalibrasiya başladı — düymələri ardıcıl basın")
    }

    fun stopCalibration() {
        calibrating = false
    }

    private fun calibrateHat() {
        val key = Ds4.CALIBRATION_KEYS[calibrationIndex]
        val hit = when (key) {
            "dpadUp" -> hatY < -0.5f
            "dpadDown" -> hatY > 0.5f
            "dpadLeft" -> hatX < -0.5f
            "dpadRight" -> hatX > 0.5f
            else -> false
        }
        if (abs(hatX) < 0.5f && abs(hatY) < 0.5f) hatHeld = false
        if (hit && !hatHeld) {
            // D-pad HAT oxu ilə işləyir — standart kod qalır, HAT fallback onu tutur
            hatHeld = true
            advanceCalibration()
        }
    }

    private fun advanceCalibration() {
        calibrationIndex += 1
        if (calibrationIndex >= Ds4.CALIBRATION_KEYS.size) {
            calibrating = false
            calibrationIndex = 0
            saveMapping()
            toast("Kalibrasiya tamamlandı və yadda saxlandı")
        }
    }

    fun resetMapping() {
        calibrating = false
        mapListening = null
        activeMap.clear()
        activeMap.putAll(Ds4.DEFAULT_MAP)
        saveMapping()
        toast("Standart DS4 sxemi bərpa olundu")
    }

    private fun saveMapping() {
        prefs.edit().apply {
            activeMap.forEach { (k, v) -> putInt("map_$k", v) }
        }.apply()
    }

    private fun loadMapping() {
        for (k in Ds4.KEYS) {
            if (prefs.contains("map_$k")) activeMap[k] = prefs.getInt("map_$k", Ds4.DEFAULT_MAP.getValue(k))
        }
    }

    // ==================== Test ====================
    fun startTest() {
        if (device == null) { toast("Əvvəlcə pultu qoşun"); return }
        calibrating = false
        clearResults()
        testMode = true
        testFinished = false
        testIndex = 0
        testStartedAt = SystemClock.uptimeMillis()
    }

    private fun clearResults() {
        working.clear(); problems.clear(); all.clear()
        for (i in stepStatus.indices) stepStatus[i] = "pending"
    }

    private fun checkTestStep() {
        if (testIndex >= Ds4.TEST_SEQUENCE.size) { finishTest(); return }
        val step = Ds4.TEST_SEQUENCE[testIndex]
        val t = SystemClock.uptimeMillis()
        if (state[step.id] == true) {
            working.add(ResultRow(step.name, "✓ İşləyir", "basıldı", "ok"))
            all.add(ResultRow(step.name, "✓ İşləyir", "basıldı", "ok"))
            advanceStep("ok", t)
        } else if (t - testStartedAt > Ds4.TEST_TIMEOUT_MS) {
            problems.add(
                ResultRow(
                    step.name, "Cavab vermir",
                    "${step.name} ${Ds4.TEST_TIMEOUT_MS / 1000} saniyə ərzində basılmadı — cavab vermir.", "problem",
                )
            )
            all.add(ResultRow(step.name, "✗ Problem", "cavab verməyib", "problem"))
            advanceStep("fail", t)
        }
    }

    private fun advanceStep(status: String, t: Long) {
        stepStatus[testIndex] = status
        testIndex += 1
        testStartedAt = t
        if (testIndex >= Ds4.TEST_SEQUENCE.size) finishTest()
    }

    fun skipTest() {
        if (!testMode || testIndex >= Ds4.TEST_SEQUENCE.size) return
        val step = Ds4.TEST_SEQUENCE[testIndex]
        problems.add(ResultRow(step.name, "Keçilib", "Operator bu elementi yoxlamayı buraxdı.", "skip"))
        all.add(ResultRow(step.name, "! Keçildi", "—", "skip"))
        advanceStep("skip", SystemClock.uptimeMillis())
    }

    private fun finishTest() {
        if (!testMode) return
        testMode = false
        testFinished = true
        val count = problems.size
        toast(if (count == 0) "Test bitdi — problem yoxdur" else "Test bitdi — $count problem")
        finishedEvent += 1
    }

    fun resetAll() {
        testMode = false
        testFinished = false
        testIndex = 0
        clearResults()
        clearInput()
        toast("Hər şey sıfırlandı")
    }

    // ==================== Vibrasiya ====================
    fun rumble(ms: Long, amplitude: Int, label: String) {
        val d = device
        if (d == null) {
            vibStatus = Status("Pult qoşulmayıb.", "err")
            toast("Əvvəlcə pultu qoşun")
            return
        }
        try {
            val effect = VibrationEffect.createOneShot(ms, amplitude)
            if (Build.VERSION.SDK_INT >= 31) {
                val vm = d.vibratorManager
                if (vm.vibratorIds.isEmpty()) {
                    vibStatus = Status("Bu pult vibrasiyanı dəstəkləmir.", "warn")
                    return
                }
                vm.cancel()
                vm.vibrate(CombinedVibration.createParallel(effect))
            } else {
                @Suppress("DEPRECATION")
                val v = d.vibrator
                if (!v.hasVibrator()) {
                    vibStatus = Status("Bu pult vibrasiyanı dəstəkləmir (Android 12+ tövsiyə olunur).", "warn")
                    return
                }
                v.cancel()
                v.vibrate(effect)
            }
            vibStatus = Status("$label vibrasiya göndərildi (${ms}ms).", "ok")
        } catch (e: Exception) {
            vibStatus = Status("Vibrasiya xətası: ${e.message}", "err")
        }
    }

    fun stopRumble(showStatus: Boolean = true) {
        val d = device ?: return
        try {
            if (Build.VERSION.SDK_INT >= 31) d.vibratorManager.cancel()
            else @Suppress("DEPRECATION") d.vibrator.cancel()
        } catch (_: Exception) {
        }
        if (showStatus) vibStatus = Status("Vibrasiya dayandırıldı.", "muted")
    }

    // ==================== Batareya ====================
    private fun readBattery(force: Boolean = false) {
        val t = SystemClock.uptimeMillis()
        if (!force && t - lastBatteryRead < 3000) return
        lastBatteryRead = t
        val d = device
        if (d == null || Build.VERSION.SDK_INT < 31) {
            autoBattery = null
            autoCharging = false
            return
        }
        try {
            val bs = d.batteryState
            autoBattery = if (bs.isPresent && !bs.capacity.isNaN()) bs.capacity else null
            autoCharging = bs.status == BatteryState.STATUS_CHARGING
        } catch (_: Exception) {
            autoBattery = null
        }
    }

    /** Göstəriləcək batareya faizi: avtomatik oxunubsa o, yoxsa əl ilə seçilən. */
    val batteryPercent: Int?
        get() = autoBattery?.let { (it * 100).toInt() } ?: manualBattery

    // ==================== Export ====================
    fun exportText(): String = buildString {
        appendLine("=== DualShock Pult Yoxlama Nəticəsi ===")
        appendLine("Tarix: " + SimpleDateFormat("dd.MM.yyyy HH:mm:ss", Locale.getDefault()).format(Date()))
        device?.let { appendLine("Pult: ${it.name}") }
        appendLine("----------------------------------------")
        appendLine("İşləyən elementlər:")
        if (working.isEmpty()) appendLine("  (yoxdur)")
        working.forEach { appendLine("  - ${it.name}: ${it.note}") }
        appendLine()
        appendLine("Problemlər:")
        if (problems.isEmpty()) appendLine("  Heç bir problem tapılmadı.")
        problems.forEach { appendLine("  - ${it.name}: ${it.status} — ${it.note}") }
        appendLine()
        appendLine("Bütün elementlər:")
        all.forEach { appendLine("  - ${it.name}: ${it.status} (${it.note})") }
        appendLine()
        val auto = autoBattery
        when {
            auto != null -> appendLine("Batareya (avtomatik): ${(auto * 100).toInt()}%")
            manualBattery != null -> appendLine("Batareya (əl ilə): $manualBattery%")
            else -> appendLine("Batareya: --")
        }
    }

    fun exportFileName(): String =
        "dualshock_yoxlama_" + SimpleDateFormat("yyyyMMdd", Locale.US).format(Date()) + ".txt"
}
