#!/usr/bin/env python3
import RPi.GPIO as GPIO
import time
import os
import sys
import cv2
import numpy as np

print("Creating motion detection script with OpenCV GUI...")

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

# Create OpenCV windows for GUI
cv2.namedWindow('Camera Feed', cv2.WINDOW_NORMAL)
cv2.namedWindow('Motion Detection', cv2.WINDOW_NORMAL)
cv2.namedWindow('Status', cv2.WINDOW_NORMAL)

# Resize windows to fit on screen
cv2.resizeWindow('Camera Feed', 320, 240)
cv2.resizeWindow('Motion Detection', 320, 240)
cv2.resizeWindow('Status', 400, 150)

def create_status_image(frame_count, led_status, detection_status):
    """Create a status display image"""
    status_img = np.zeros((150, 400, 3), dtype=np.uint8)
    
    # Add text information
    font = cv2.FONT_HERSHEY_SIMPLEX
    cv2.putText(status_img, f"Frame: {frame_count}", (10, 30), font, 0.7, (255, 255, 255), 2)
    
    # LED status with color coding
    led_color = (0, 255, 0) if led_status else (0, 0, 255)
    led_text = "LED: ON" if led_status else "LED: OFF"
    cv2.putText(status_img, led_text, (10, 60), font, 0.7, led_color, 2)
    
    # Detection status
    detection_color = (0, 255, 255) if detection_status else (255, 255, 255)
    detection_text = "MOTION DETECTED!" if detection_status else "No motion"
    cv2.putText(status_img, detection_text, (10, 90), font, 0.7, detection_color, 2)
    
    # Instructions
    cv2.putText(status_img, "Press 'q' to quit", (10, 120), font, 0.5, (128, 128, 128), 1)
    
    return status_img

try:
    print("Starting object/motion detection with OpenCV GUI. Press 'q' to exit.")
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
        display_frame = frame.copy()
        
        # Process detected objects
        for cnt in contours:
            if cv2.contourArea(cnt) > 1000:  # Only consider large enough objects
                object_detected = True
                # Draw contour on the display frame
                cv2.drawContours(display_frame, [cnt], -1, (0, 255, 0), 2)
                
                # Draw bounding rectangle
                x, y, w, h = cv2.boundingRect(cnt)
                cv2.rectangle(display_frame, (x, y), (x+w, y+h), (255, 0, 0), 2)
                
                # Add motion label
                cv2.putText(display_frame, "MOTION", (x, y-10), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)

        # Control LED
        if object_detected:
            GPIO.output(LED_PIN, GPIO.HIGH)
            print("Object detected! LED ON")
        else:
            GPIO.output(LED_PIN, GPIO.LOW)

        # Create colored mask for better visualization
        fgmask_colored = cv2.applyColorMap(fgmask, cv2.COLORMAP_HOT)
        
        # Create and display status information
        status_img = create_status_image(frame_count, object_detected, object_detected)
        
        # Display all windows
        cv2.imshow('Camera Feed', display_frame)
        cv2.imshow('Motion Detection', fgmask_colored)
        cv2.imshow('Status', status_img)
        
        # Check for quit key
        key = cv2.waitKey(1) & 0xFF
        if key == ord('q') or key == 27:  # 'q' key or ESC
            print("Quit key pressed. Exiting...")
            break

        # Shorter delay for more responsive GUI
        time.sleep(0.1)

except KeyboardInterrupt:
    print("Exiting...")

finally:
    GPIO.output(LED_PIN, GPIO.LOW)
    GPIO.cleanup()
    cv2.destroyAllWindows()
    print("Cleanup completed.")
