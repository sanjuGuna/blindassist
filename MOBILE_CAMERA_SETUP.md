# Mobile Camera Setup Guide

## Using IP Webcam on Android Phone

This guide will help you set up your Android phone as a wireless camera for the Blind Assist system.

### Prerequisites
- Android phone with IP Webcam app installed
- PC and phone on the same WiFi network
- Updated configuration files (already done!)

### Steps to Set Up Mobile Camera

#### 1. Install IP Webcam App on Your Phone
- Go to Google Play Store
- Search for "IP Webcam" (by Pavel Khlebovich)
- Install the app

#### 2. Connect Phone to WiFi
- Make sure your phone is connected to the same WiFi network as your PC

#### 3. Start the IP Webcam Server
- Open the IP Webcam app
- Scroll down and click **"Start server"** button
- The app will display your phone's IP address and port (usually `8080`)
- Example: `192.168.1.100:8080`

#### 4. Note Your Phone's IP Address
- You'll see something like:
  ```
  IP: 192.168.1.100
  Port: 8080
  ```

#### 5. Update Configuration Files
Update the `MOBILE_CAMERA_IP` in these files:

**assistive_navigation.py:**
```python
MOBILE_CAMERA_IP = "YOUR_PHONE_IP"  # e.g., "192.168.1.100"
```

**blindassisy.py:**
```python
MOBILE_CAMERA_IP = "YOUR_PHONE_IP"  # e.g., "192.168.1.100"
```

**detect.py:**
```python
MOBILE_CAMERA_IP = "YOUR_PHONE_IP"  # e.g., "192.168.1.100"
```

#### 6. Run Your Application
```bash
python assistive_navigation.py
```

### Troubleshooting

#### Camera Not Connecting
1. **Check WiFi Connection**: Ensure phone and PC are on the same network
2. **Check IP Address**: Verify you entered the correct IP address
3. **Check Server Status**: Make sure "Start server" is active on the phone app
4. **Check Firewall**: Temporarily disable firewall if connection still fails

#### Reconnection Issues
The app will automatically try to reconnect if the connection is lost:
- If phone WiFi disconnects, restart the IP Webcam server
- The app will reconnect automatically

#### Performance Issues
- If frames are slow, reduce frame resolution in the IP Webcam app settings
- Try moving closer to the WiFi router
- Reduce processing load on the PC

### Quick Test
To test if your mobile camera is working before running the full app:

```bash
python detect.py
```

This simpler script will show real-time detection results.

### Camera Mode Options

#### Mobile Camera (Recommended)
```python
CAMERA_MODE = 'mobile'
USE_MOBILE_CAMERA = True
```

#### Built-in Webcam (Fallback)
```python
CAMERA_MODE = 'builtin'
USE_MOBILE_CAMERA = False
```

The app will **automatically fallback** to built-in camera if mobile camera is unavailable!

### Tips for Best Performance
- Keep phone 1-2 meters away from PC
- Point phone camera at the area you want to monitor
- Avoid direct sunlight on camera lens
- Keep phone WiFi signal strong
- Close other bandwidth-heavy apps on phone

### Additional IP Webcam Settings
In the IP Webcam app, you can adjust:
- Resolution: Lower resolution = better FPS
- Rotation: Adjust camera orientation
- Quality: Balance between quality and speed

---

**Happy navigating!** 🎯
