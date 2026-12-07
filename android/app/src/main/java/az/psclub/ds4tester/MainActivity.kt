package az.psclub.ds4tester

import android.hardware.input.InputManager
import android.os.Bundle
import android.view.InputDevice
import android.view.KeyEvent
import android.view.MotionEvent
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge

class MainActivity : ComponentActivity(), InputManager.InputDeviceListener {
    private lateinit var tester: Tester
    private lateinit var inputManager: InputManager

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        tester = Tester(applicationContext)
        inputManager = getSystemService(InputManager::class.java)
        inputManager.registerInputDeviceListener(this, null)
        setContent { App(tester) }
    }

    override fun onResume() {
        super.onResume()
        tester.refreshDevice(silent = true)
    }

    override fun onDestroy() {
        inputManager.unregisterInputDeviceListener(this)
        tester.stopRumble(showStatus = false)
        super.onDestroy()
    }

    // ---------- Pultun qoşulması / ayrılması ----------
    override fun onInputDeviceAdded(deviceId: Int) {
        tester.refreshDevice()
    }

    override fun onInputDeviceRemoved(deviceId: Int) {
        tester.refreshDevice()
    }

    override fun onInputDeviceChanged(deviceId: Int) {
        tester.refreshDevice(silent = true)
    }

    // ---------- Giriş: pultdan gələn hər şeyi UI-dan əvvəl tuturuq ----------
    private fun fromGamepad(source: Int, keyCode: Int = KeyEvent.KEYCODE_UNKNOWN): Boolean =
        (source and InputDevice.SOURCE_GAMEPAD) == InputDevice.SOURCE_GAMEPAD ||
            (source and InputDevice.SOURCE_JOYSTICK) == InputDevice.SOURCE_JOYSTICK ||
            KeyEvent.isGamepadButton(keyCode)

    override fun dispatchKeyEvent(event: KeyEvent): Boolean {
        if (fromGamepad(event.source, event.keyCode)) {
            when (event.action) {
                KeyEvent.ACTION_DOWN -> if (event.repeatCount == 0) tester.onKey(event.keyCode, true, event.device)
                KeyEvent.ACTION_UP -> tester.onKey(event.keyCode, false, event.device)
            }
            return true
        }
        return super.dispatchKeyEvent(event)
    }

    override fun dispatchGenericMotionEvent(ev: MotionEvent): Boolean {
        if (ev.isFromSource(InputDevice.SOURCE_JOYSTICK) && ev.action == MotionEvent.ACTION_MOVE) {
            tester.onMotion(ev)
            return true
        }
        return super.dispatchGenericMotionEvent(ev)
    }
}
