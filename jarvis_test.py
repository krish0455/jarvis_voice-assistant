import speech_recognition as sr
import pyttsx3
import datetime
import os
import webbrowser
import threading
import time
import winsound
import re
import pythoncom
import spotipy
from spotipy.oauth2 import SpotifyOAuth

SPOTIFY_CLIENT_ID = "d0d029d515644ace8c932839b0d8761f"
SPOTIFY_CLIENT_SECRET = "paste_your_secret_here"
SPOTIFY_REDIRECT_URI = "http://127.0.0.1:8888/callback"

sp = spotipy.Spotify(
    auth_manager=SpotifyOAuth(
        client_id=SPOTIFY_CLIENT_ID,
        client_secret=SPOTIFY_CLIENT_SECRET,
        redirect_uri=SPOTIFY_REDIRECT_URI,
        scope="user-modify-playback-state user-read-playback-state",
    )
)

recognizer = sr.Recognizer()


def speak(text):
    print("Jarvis:", text)
    local_engine = pyttsx3.init()
    local_engine.setProperty("rate", 175)
    local_engine.say(text)
    local_engine.runAndWait()
    local_engine.stop()


def listen():
    with sr.Microphone() as source:
        recognizer.adjust_for_ambient_noise(source, duration=0.5)
        print("Listening...")
        audio = recognizer.listen(source)
    try:
        command = recognizer.recognize_google(audio)
        print("You said:", command)
        return command.lower()
    except:
        return ""


def greet():
    hour = datetime.datetime.now().hour
    if hour < 12:
        greeting = "Good morning, sir."
    elif hour < 18:
        greeting = "Good afternoon, sir."
    else:
        greeting = "Good evening, sir."
    speak("Initializing Jarvis. All systems online.")
    speak(greeting)


def tell_time():
    now = datetime.datetime.now().strftime("%I:%M %p")
    speak(f"The time is {now}, sir.")


def tell_date():
    today = datetime.datetime.now().strftime("%A, %B %d, %Y")
    speak(f"Today is {today}.")


def open_app(command):
    apps = {
        "notepad": "notepad.exe",
        "calculator": "calc.exe",
        "chrome": "chrome.exe",
        "vs code": "code",
        "code": "code",
    }
    for name, exe in apps.items():
        if name in command:
            speak(f"Opening {name}, sir.")
            os.system(f"start {exe}")
            return True
    return False


def close_app(command):
    apps = {
        "notepad": "notepad.exe",
        "calculator": "CalculatorApp.exe",
        "chrome": "chrome.exe",
        "code": "Code.exe",
    }
    for name, exe in apps.items():
        if name in command:
            speak(f"Closing {name}, sir.")
            os.system(f"taskkill /f /im {exe}")
            return True
    return False


def ensure_spotify_open():
    """Make sure there's an active Spotify device to play on. If not,
    open the desktop app (or web player as a fallback) and wait briefly
    for it to register as an available device."""
    devices = sp.devices().get("devices", [])
    if devices:
        return devices

    speak("Opening Spotify, sir.")
    # Try the desktop app first (Windows). Falls back to the web player
    # if the desktop app isn't installed/registered as a protocol handler.
    try:
        os.system("start spotify:")
    except Exception:
        webbrowser.open("https://open.spotify.com")

    # Give the app a few seconds to launch and register a device.
    for _ in range(10):
        time.sleep(1)
        devices = sp.devices().get("devices", [])
        if devices:
            break

    return devices


def extract_song_name(command):
    """Pull the song name out of a spoken command like
    'jarvis play believer by imagine dragons on spotify'."""
    song = command.lower()
    for word in ["jarvis", "please", "on spotify", "spotify", "play", "song"]:
        song = song.replace(word, "")
    return song.strip()


def play_song(command):
    song_name = extract_song_name(command)

    if not song_name:
        speak("What song should I play, sir?")
        song_name = extract_song_name(listen())

    if not song_name:
        speak("I didn't catch a song name, sir.")
        return

    speak(f"Searching for {song_name}, sir.")
    results = sp.search(q=song_name, limit=1, type="track")
    tracks = results["tracks"]["items"]
    if not tracks:
        speak("I couldn't find that song, sir.")
        return

    track = tracks[0]
    uri = track["uri"]

    devices = ensure_spotify_open()
    if not devices:
        speak(
            "I couldn't find an active Spotify device, sir. Please make sure Spotify is installed and signed in."
        )
        return

    device_id = devices[0]["id"]
    sp.start_playback(device_id=device_id, uris=[uri])
    speak(f"Playing {track['name']} by {track['artists'][0]['name']}, sir.")


def next_song():
    sp.next_track()
    speak("Skipping to next track, sir.")


def previous_song():
    sp.previous_track()
    speak("Playing previous track, sir.")


def pause_song():
    sp.pause_playback()
    speak("Paused, sir.")


def resume_song():
    sp.start_playback()
    speak("Resuming, sir.")


def change_volume(direction):
    current = sp.current_playback()
    if not current:
        speak("Nothing is playing right now, sir.")
        return
    vol = current["device"]["volume_percent"]
    if direction == "up":
        vol = min(100, vol + 20)
    else:
        vol = max(0, vol - 20)
    sp.volume(vol)
    speak(f"Volume set to {vol} percent, sir.")


def set_timer(command):
    words = command.split()
    minutes = 0
    for word in words:
        if word.isdigit():
            minutes = int(word)
    if minutes == 0:
        speak("How many minutes should the timer be, sir?")
        response = listen()
        for word in response.split():
            if word.isdigit():
                minutes = int(word)
    if minutes > 0:
        speak(f"Setting a timer for {minutes} minutes, sir.")
        threading.Thread(target=timer_thread, args=(minutes,)).start()
    else:
        speak("I couldn't understand the duration, sir.")


def timer_thread(minutes):
    pythoncom.CoInitialize()
    time.sleep(minutes * 60)
    speak("Sir, your timer is complete.")
    for _ in range(3):
        winsound.Beep(1000, 500)
    pythoncom.CoUninitialize()


def alarm_thread(wait_seconds):
    pythoncom.CoInitialize()
    time.sleep(wait_seconds)
    speak("Sir, it's time. Your alarm is ringing.")
    for _ in range(5):
        winsound.Beep(1000, 500)
    pythoncom.CoUninitialize()


def set_alarm(command):
    speak("What time should I set the alarm for, sir? Please say it like 7 30 AM.")
    response = listen()
    try:
        cleaned = response.upper().replace(":", " ").replace(".", "")
        cleaned = re.sub(r"\s+", " ", cleaned).strip()
        alarm_time = datetime.datetime.strptime(cleaned, "%I %M %p")
        now = datetime.datetime.now()
        alarm_datetime = now.replace(
            hour=alarm_time.hour, minute=alarm_time.minute, second=0, microsecond=0
        )
        if alarm_datetime < now:
            alarm_datetime += datetime.timedelta(days=1)
        wait_seconds = (alarm_datetime - now).total_seconds()
        speak(f"Alarm set for {alarm_datetime.strftime('%I:%M %p')}, sir.")
        threading.Thread(target=alarm_thread, args=(wait_seconds,)).start()
    except:
        speak("Sorry, I couldn't understand that time format, sir.")


def process_command(command):
    if "time" in command:
        tell_time()
    elif "date" in command:
        tell_date()
    elif "play" in command:
        play_song(command)
    elif "open" in command:
        if not open_app(command):
            speak("I don't recognize that application, sir.")
    elif "close" in command:
        if not close_app(command):
            speak("I don't recognize that application, sir.")
    elif "next song" in command or "skip" in command:
        next_song()
    elif "previous song" in command:
        previous_song()
    elif "pause" in command:
        pause_song()
    elif "resume" in command:
        resume_song()
    elif "volume up" in command:
        change_volume("up")
    elif "volume down" in command:
        change_volume("down")
    elif "timer" in command:
        set_timer(command)
    elif "alarm" in command:
        set_alarm(command)
    elif "who are you" in command or "your name" in command:
        speak("I am Jarvis, your personal assistant. How can I help you, sir?")
    elif "stop" in command or "exit" in command or "shut down" in command:
        speak("Shutting down. Goodbye, sir.")
        exit()
    else:
        speak("I'm not sure how to help with that yet, sir.")


def run():
    greet()
    while True:
        print("Listening for wake word...")
        heard = listen()

        if not heard:
            continue

        if "stop" in heard or "shut down" in heard:
            speak("Shutting down. Goodbye, sir.")
            break

        if "jarvis" in heard:
            # Strip the wake word out — if a command was said in the same
            # breath ("jarvis play mera man"), use it immediately instead
            # of listening a second time.
            command = heard.replace("jarvis", "").strip()

            if not command:
                speak("Yes, sir?")
                command = listen()

            if command:
                process_command(command)
            else:
                speak("I didn't catch that, sir. Please say it again.")


if __name__ == "__main__":
    run()
    #tested the jarvis model 03
