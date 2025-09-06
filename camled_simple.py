#!/usr/bin/env python3
import RPi.GPIO as GPIO
import time
import os
import sys
import cv2

print("Creating simplified motion detection script...")

# ---------------- GPIO Setup ----------------
LED_PIN = 18
GPIO.setwarnings(False)
GPIO.setmode(GPIO.BCM)
GPIO.setup(LED_PIN, GPIO.OUT)

# ---------------- Camera Functions ----------------
def capture_frame():
    """Capture a single frame using rpicam-still"""
    try:
        # Save to temp file
        temp_file = "/tmp/camera_frame.jpg"
        result = os.system(f"rpicam-still -o {temp_file} --timeout 100 --nopreview --width 640 --height 480 > /dev/null 2>&1")
        
        if result == 0 and os.path.exists(temp_file):
            # Read the image
            frame = cv2.imread(temp_file)
            os.remove(temp_file)  # Clean up
            return frame
        else:
            return None
    except Exception as e:
        print(f"Error capturing frame: {e}")
        return None

# Test camera
print("Testing camera...")
test_frame = capture_frame()
if test_frame is None:
    print("Error: Could not capture test frame")
    GPIO.cleanup()
    sys.exit(1)

print("Camera working! Starting motion detection...")

# Initialize background subtractor for motion detection
fgbg = cv2.createBackgroundSubtractorMOG2(history=50, varThreshold=16, detectShadows=False)

try:
    print("Starting object/motion detection. Press Ctrl+C to exit.")
    frame_count = 0
    
    while True:
        # Capture frame
        frame = capture_frame()
        
        if frame is None:
            print(f"Failed to capture frame {frame_count}")
            time.sleep(1)
            continue
        
        frame_count += 1
        if frame_count % 5 == 0:
            print(f"Processed {frame_count} frames")

        # Apply background subtraction
        fgmask = fgbg.apply(frame)
        
        # Remove noise
        fgmask = cv2.medianBlur(fgmask, 5)
        
        # Find contours (objects)
        contours, _ = cv2.findContours(fgmask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        object_detected = False
        for cnt in contours:
            if cv2.contourArea(cnt) > 1000:  # Only consider large enough objects
                object_detected = True
                break

        # Control LED
        if object_detected:
            GPIO.output(LED_PIN, GPIO.HIGH)
            print("Object detected! LED ON")
        else:
            GPIO.output(LED_PIN, GPIO.LOW)

        # Delay to prevent overwhelming the system and camera
        time.sleep(0.5)

except KeyboardInterrupt:
    print("Exiting...")

finally:
    GPIO.output(LED_PIN, GPIO.LOW)
    GPIO.cleanup()
    print("Cleanup completed.")
