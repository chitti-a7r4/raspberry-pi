import RPi.GPIO as GPIO
import time

# Setup
GPIO.setwarnings(False)       # Disable warnings
GPIO.setmode(GPIO.BCM)        # Use BCM pin numbering
GPIO.setup(18, GPIO.OUT)      # Set GPIO 18 as output

try:
    while True:
        GPIO.output(18, True)   # LED ON
        time.sleep(1)           # Wait 1 second
        GPIO.output(18, False)  # LED OFF
        time.sleep(1)           # Wait 1 second

except KeyboardInterrupt:
    # If Ctrl+C is pressed, cleanup and exit
    GPIO.cleanup()
    print("LED blinking stopped and GPIO cleaned up.")
