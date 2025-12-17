// Toggle password visibility
function togglePassword(fieldId) {
    const field = document.getElementById(fieldId);
    field.type = field.type === 'password' ? 'text' : 'password';
}

// Update volume display
function updateVolumeDisplay(value) {
    document.getElementById('volume-display').textContent = parseFloat(value).toFixed(1) + 'x';
}

// Show status message
function showStatus(message, isError = false) {
    const statusDiv = document.getElementById('status-message');
    statusDiv.textContent = message;
    statusDiv.className = 'status-message ' + (isError ? 'error' : 'success');

    // Auto-hide after 5 seconds
    setTimeout(() => {
        statusDiv.style.display = 'none';
    }, 5000);
}

// Load current configuration
async function loadCurrentConfig() {
    try {
        const response = await fetch('/api/config');
        if (!response.ok) throw new Error('Failed to load config');

        const config = await response.json();

        // Populate form fields
        document.getElementById('wifi_ssid').value = config.wifi_ssid || '';
        document.getElementById('wifi_password').value = config.wifi_password || '';
        document.getElementById('mqtt_server').value = config.mqtt_server || '';
        document.getElementById('mqtt_port').value = config.mqtt_port || 1883;
        document.getElementById('mqtt_user').value = config.mqtt_user || '';
        document.getElementById('mqtt_password').value = config.mqtt_password || '';
        document.getElementById('mqtt_client_id').value = config.mqtt_client_id || 'ESP32-S3-FSR';
        document.getElementById('audio_volume').value = config.audio_volume || 1.0;
        document.getElementById('audio_language').value = config.audio_language || 'EN';
        updateVolumeDisplay(config.audio_volume || 1.0);

        showStatus('✓ Configuration loaded successfully');
    } catch (error) {
        showStatus('✗ Failed to load configuration: ' + error.message, true);
    }
}

// Save configuration
async function saveConfig(formData) {
    const submitBtn = document.querySelector('.btn-primary');
    submitBtn.classList.add('loading');

    try {
        const response = await fetch('/api/save', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(formData)
        });

        if (!response.ok) throw new Error('Failed to save config');

        const result = await response.json();

        if (result.success) {
            showStatus('✓ Configuration saved! Device will restart in 3 seconds...');

            // Show countdown
            let countdown = 3;
            const countdownInterval = setInterval(() => {
                countdown--;
                if (countdown > 0) {
                    showStatus(`✓ Configuration saved! Device will restart in ${countdown} seconds...`);
                } else {
                    clearInterval(countdownInterval);
                    showStatus('🔄 Restarting device...');
                }
            }, 1000);
        } else {
            throw new Error(result.message || 'Unknown error');
        }
    } catch (error) {
        submitBtn.classList.remove('loading');
        showStatus('✗ Failed to save: ' + error.message, true);
    }
}

// Form submission handler
document.getElementById('config-form').addEventListener('submit', async (e) => {
    e.preventDefault();

    const formData = {
        wifi_ssid: document.getElementById('wifi_ssid').value.trim(),
        wifi_password: document.getElementById('wifi_password').value,
        mqtt_server: document.getElementById('mqtt_server').value.trim(),
        mqtt_port: parseInt(document.getElementById('mqtt_port').value),
        mqtt_user: document.getElementById('mqtt_user').value.trim(),
        mqtt_password: document.getElementById('mqtt_password').value,
        mqtt_client_id: document.getElementById('mqtt_client_id').value.trim(),
        audio_volume: parseFloat(document.getElementById('audio_volume').value),
        audio_language: document.getElementById('audio_language').value
    };

    // Validation
    if (!formData.wifi_ssid || !formData.wifi_password) {
        showStatus('✗ WiFi SSID and password are required', true);
        return;
    }

    if (!formData.mqtt_server || !formData.mqtt_user) {
        showStatus('✗ MQTT server and username are required', true);
        return;
    }

    if (formData.mqtt_port < 1 || formData.mqtt_port > 65535) {
        showStatus('✗ MQTT port must be between 1 and 65535', true);
        return;
    }

    await saveConfig(formData);
});

// Load config on page load
window.addEventListener('DOMContentLoaded', () => {
    loadCurrentConfig();
});
