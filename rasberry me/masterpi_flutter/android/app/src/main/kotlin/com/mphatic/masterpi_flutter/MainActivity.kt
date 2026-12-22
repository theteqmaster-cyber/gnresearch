package com.mphatic.masterpi_flutter

import android.Manifest
import android.app.Activity
import android.content.Intent
import android.content.pm.PackageManager
import android.media.MediaRecorder
import android.net.Uri
import android.os.Build
import android.provider.OpenableColumns
import androidx.core.app.ActivityCompat
import androidx.core.content.ContextCompat
import androidx.core.content.FileProvider
import io.flutter.embedding.android.FlutterActivity
import io.flutter.embedding.engine.FlutterEngine
import io.flutter.plugin.common.MethodChannel
import java.io.File
import java.io.FileOutputStream
import kotlin.math.min

class MainActivity : FlutterActivity() {
    private val MIC_CHANNEL = "masterpi/mic"
    private val NATIVE_CHANNEL = "wakina/native"
    private val REQ_AUDIO = 45459
    private val REQ_PICK_FILE = 45460
    private var recorder: MediaRecorder? = null
    private var outputPath: String? = null
    private var pendingPermResult: MethodChannel.Result? = null
    private var pendingPickResult: MethodChannel.Result? = null

    override fun configureFlutterEngine(flutterEngine: FlutterEngine) {
        super.configureFlutterEngine(flutterEngine)

        MethodChannel(flutterEngine.dartExecutor.binaryMessenger, MIC_CHANNEL).setMethodCallHandler { call, result ->
            when (call.method) {
                "hasPermission" -> {
                    val granted = ContextCompat.checkSelfPermission(this, Manifest.permission.RECORD_AUDIO) == PackageManager.PERMISSION_GRANTED
                    result.success(granted)
                }
                "requestPermission" -> {
                    val granted = ContextCompat.checkSelfPermission(this, Manifest.permission.RECORD_AUDIO) == PackageManager.PERMISSION_GRANTED
                    if (granted) {
                        result.success(true)
                    } else {
                        pendingPermResult = result
                        ActivityCompat.requestPermissions(this, arrayOf(Manifest.permission.RECORD_AUDIO), REQ_AUDIO)
                    }
                }
                "startRecording" -> {
                    val granted = ContextCompat.checkSelfPermission(this, Manifest.permission.RECORD_AUDIO) == PackageManager.PERMISSION_GRANTED
                    if (!granted) {
                        result.error("NO_PERMISSION", "Microphone permission not granted", null)
                        return@setMethodCallHandler
                    }
                    try {
                        stopRecorderInternal(deleteFile = true)
                        val outFile = File(cacheDir, "wakina_voice_${System.currentTimeMillis()}.m4a")
                        outputPath = outFile.absolutePath
                        val rec = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.S) {
                            MediaRecorder(this)
                        } else {
                            @Suppress("DEPRECATION")
                            MediaRecorder()
                        }
                        rec.setAudioSource(MediaRecorder.AudioSource.MIC)
                        rec.setOutputFormat(MediaRecorder.OutputFormat.MPEG_4)
                        rec.setAudioEncoder(MediaRecorder.AudioEncoder.AAC)
                        rec.setAudioSamplingRate(16000)
                        rec.setAudioEncodingBitRate(32000)
                        rec.setAudioChannels(1)
                        rec.setOutputFile(outputPath)
                        rec.prepare()
                        rec.start()
                        recorder = rec
                        result.success(outputPath)
                    } catch (e: Exception) {
                        stopRecorderInternal(deleteFile = true)
                        result.error("REC_START_ERR", e.message ?: "Failed to start recording", null)
                    }
                }
                "getAmplitude" -> {
                    val amp = try {
                        val raw = recorder?.maxAmplitude ?: 0
                        min(1.0, raw / 18000.0)
                    } catch (_: Exception) {
                        0.0
                    }
                    result.success(amp)
                }
                "stopRecording" -> {
                    val path = stopRecorderInternal(deleteFile = false)
                    result.success(path)
                }
                "cancelRecording" -> {
                    stopRecorderInternal(deleteFile = true)
                    result.success(true)
                }
                else -> result.notImplemented()
            }
        }

        MethodChannel(flutterEngine.dartExecutor.binaryMessenger, NATIVE_CHANNEL).setMethodCallHandler { call, result ->
            when (call.method) {
                "shareFile" -> {
                    val path = call.argument<String>("path") ?: ""
                    val mime = call.argument<String>("mime") ?: "*/*"
                    val title = call.argument<String>("title") ?: "Share from Wakina"
                    try {
                        val f = File(path)
                        if (!f.exists()) {
                            result.error("NO_FILE", "File not found", null)
                            return@setMethodCallHandler
                        }
                        val uri = FileProvider.getUriForFile(this, "${applicationContext.packageName}.wakina.fileprovider", f)
                        val shareIntent = Intent(Intent.ACTION_SEND).apply {
                            type = mime
                            putExtra(Intent.EXTRA_STREAM, uri)
                            addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
                        }
                        startActivity(Intent.createChooser(shareIntent, title))
                        result.success(true)
                    } catch (e: Exception) {
                        result.error("SHARE_ERR", e.message ?: "Could not share file", null)
                    }
                }
                "pickFile" -> {
                    if (pendingPickResult != null) {
                        result.error("BUSY", "File picker already open", null)
                        return@setMethodCallHandler
                    }
                    pendingPickResult = result
                    try {
                        val intent = Intent(Intent.ACTION_OPEN_DOCUMENT).apply {
                            addCategory(Intent.CATEGORY_OPENABLE)
                            type = "*/*"
                        }
                        @Suppress("DEPRECATION")
                        startActivityForResult(intent, REQ_PICK_FILE)
                    } catch (e: Exception) {
                        pendingPickResult = null
                        result.error("PICK_ERR", e.message ?: "Could not open file picker", null)
                    }
                }
                else -> result.notImplemented()
            }
        }
    }

    @Deprecated("Uses standard activity result for lightweight file picking")
    override fun onActivityResult(requestCode: Int, resultCode: Int, data: Intent?) {
        super.onActivityResult(requestCode, resultCode, data)
        if (requestCode == REQ_PICK_FILE) {
            val cb = pendingPickResult
            pendingPickResult = null
            if (cb == null) return
            if (resultCode != Activity.RESULT_OK || data?.data == null) {
                cb.success(null)
                return
            }
            val uri: Uri = data.data!!
            try {
                var displayName = "upload_${System.currentTimeMillis()}"
                contentResolver.query(uri, null, null, null, null)?.use { cursor ->
                    val nameIdx = cursor.getColumnIndex(OpenableColumns.DISPLAY_NAME)
                    if (nameIdx >= 0 && cursor.moveToFirst()) {
                        val v = cursor.getString(nameIdx)
                        if (!v.isNullOrBlank()) displayName = v
                    }
                }
                val safeName = displayName.replace(Regex("[^a-zA-Z0-9._ -]"), "_")
                val dest = File(cacheDir, "wakina_pick_${System.currentTimeMillis()}_$safeName")
                var totalBytes = 0L
                val maxCap = 25L * 1024L * 1024L
                contentResolver.openInputStream(uri)?.use { inp ->
                    FileOutputStream(dest).use { out ->
                        val buf = ByteArray(16384)
                        while (true) {
                            val n = inp.read(buf)
                            if (n <= 0) break
                            totalBytes += n
                            if (totalBytes > maxCap) {
                                dest.delete()
                                cb.error("TOO_LARGE", "File exceeds 25 MB Wakina Library cap", null)
                                return
                            }
                            out.write(buf, 0, n)
                        }
                    }
                }
                val ext = safeName.substringAfterLast('.', "bin").lowercase()
                cb.success(
                    mapOf(
                        "name" to safeName,
                        "path" to dest.absolutePath,
                        "size" to totalBytes,
                        "ext" to ext,
                    )
                )
            } catch (e: Exception) {
                cb.error("PICK_READ_ERR", e.message ?: "Failed to read picked file", null)
            }
        }
    }

    private fun stopRecorderInternal(deleteFile: Boolean): String? {
        val path = outputPath
        try {
            recorder?.apply {
                try { stop() } catch (_: Exception) {}
                try { reset() } catch (_: Exception) {}
                try { release() } catch (_: Exception) {}
            }
        } catch (_: Exception) {}
        recorder = null
        outputPath = null
        if (deleteFile && path != null) {
            try { File(path).delete() } catch (_: Exception) {}
            return null
        }
        return path
    }

    override fun onRequestPermissionsResult(requestCode: Int, permissions: Array<out String>, grantResults: IntArray) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults)
        if (requestCode == REQ_AUDIO) {
            val granted = grantResults.isNotEmpty() && grantResults[0] == PackageManager.PERMISSION_GRANTED
            pendingPermResult?.success(granted)
            pendingPermResult = null
        }
    }

    override fun onDestroy() {
        stopRecorderInternal(deleteFile = true)
        super.onDestroy()
    }
}
