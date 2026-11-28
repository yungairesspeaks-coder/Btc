package com.yungaires.satoshi

import android.app.Activity
import android.os.Bundle
import android.graphics.Typeface
import android.text.InputType
import android.widget.*
import okhttp3.*
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.RequestBody.Companion.toRequestBody
import java.io.IOException
import java.util.concurrent.TimeUnit

class MainActivity : Activity() {
    private val client = OkHttpClient.Builder().callTimeout(30, TimeUnit.SECONDS).build()
    private val jsonType = "application/json; charset=utf-8".toMediaType()
    private lateinit var baseUrl: EditText
    private lateinit var apiKey: EditText
    private lateinit var target: EditText
    private lateinit var capacity: EditText
    private lateinit var measuredHashrate: EditText
    private lateinit var efficiency: EditText
    private lateinit var pue: EditText
    private lateinit var cost: EditText
    private lateinit var output: TextView
    private lateinit var runButton: Button

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(28, 24, 28, 24)
        }
        val scroller = ScrollView(this)
        scroller.addView(root)
        setContentView(scroller)

        root.addView(TextView(this).apply {
            text = "SATOSHI AI MINER"
            textSize = 24f
            typeface = Typeface.DEFAULT_BOLD
        })
        root.addView(TextView(this).apply {
            text = "AI optimization dashboard • API-connected simulation"
            textSize = 13f
        })
        baseUrl = field(root, "Backend URL (HTTPS)", "https://YOUR-RAILWAY-SERVICE.up.railway.app")
        apiKey = field(root, "API key (used for this session only)", "")
        apiKey.inputType = InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_VARIATION_PASSWORD
        target = field(root, "Target hashrate (TH/s)", "5000")
        capacity = field(root, "Verified available provider capacity (TH/s)", "0")
        measuredHashrate = field(root, "Latest measured hashrate (TH/s)", "0")
        efficiency = field(root, "ASIC efficiency (J/TH)", "9.5")
        pue = field(root, "Facility PUE", "1.10")
        cost = field(root, "Electricity price (USD/kWh)", "0.08")
        runButton = Button(this).apply {
            text = "RUN SIX-ALGORITHM OPTIMIZER"
            setOnClickListener { runOptimizer() }
        }
        root.addView(runButton)
        output = TextView(this).apply {
            text = "Enter your deployed HTTPS API URL and API key, then run the optimizer.\n\nNo live miner or pool is connected by this demo."
            textSize = 14f
            setPadding(0, 20, 0, 0)
        }
        root.addView(output)
    }

    private fun field(parent: LinearLayout, label: String, value: String): EditText {
        parent.addView(TextView(this).apply { text = label; textSize = 13f })
        val edit = EditText(this).apply { setText(value); textSize = 14f; singleLine = true }
        parent.addView(edit)
        return edit
    }

    private fun runOptimizer() {
        val url = baseUrl.text.toString().trim().trimEnd('/')
        if (!url.startsWith("https://")) {
            output.text = "Use an HTTPS backend URL. Plain HTTP is blocked."
            return
        }
        val targetValue = target.text.toString().toDoubleOrNull()
        val capacityValue = capacity.text.toString().toDoubleOrNull()
        val measuredValue = measuredHashrate.text.toString().toDoubleOrNull()
        val efficiencyValue = efficiency.text.toString().toDoubleOrNull()
        val pueValue = pue.text.toString().toDoubleOrNull()
        val costValue = cost.text.toString().toDoubleOrNull()
        if (targetValue == null || capacityValue == null || measuredValue == null ||
            efficiencyValue == null || pueValue == null || costValue == null ||
            targetValue <= 0 || capacityValue < 0 || measuredValue < 0 ||
            efficiencyValue <= 0 || pueValue < 1 || costValue < 0) {
            output.text = "Check the numeric inputs and try again."
            return
        }
        val payload = """
            {
              "target_ths": $targetValue,
              "ceiling_ths": 10000,
              "reserve_fraction": 0.05,
              "providers": [
                {"id":"operator-entered-provider","verified_capacity_ths":$capacityValue,
                 "quality":1.0,"latency_ms":0,"cost_per_th_day":1.0}
              ],
              "hashrate_samples_ths": [$measuredValue],
              "alpha": 0.35,
              "regions": [],
              "efficiency_j_th": $efficiencyValue,
              "pue": $pueValue,
              "electricity_usd_kwh": $costValue,
              "reliability_providers": [],
              "reserve_ths": 0,
              "max_daily_cost_usd": 1000000,
              "shadow_mode": true
            }
        """.trimIndent()
        runButton.isEnabled = false
        output.text = "Calculating…"
        val request = Request.Builder()
            .url(url + "/api/v1/optimizer/dashboard")
            .header("X-API-Key", apiKey.text.toString())
            .post(payload.toRequestBody(jsonType))
            .build()
        client.newCall(request).enqueue(object : Callback {
            override fun onFailure(call: Call, e: IOException) {
                runOnUiThread {
                    runButton.isEnabled = true
                    output.text = "Connection failed: " + e.message +
                        "\nCheck the Railway URL, deployment, and API key."
                }
            }
            override fun onResponse(call: Call, response: Response) {
                val body = response.body?.string().orEmpty()
                runOnUiThread {
                    runButton.isEnabled = true
                    output.text = if (response.isSuccessful) body else "API " + response.code + ": " + body
                }
            }
        })
    }
}
