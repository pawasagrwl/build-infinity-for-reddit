# Infinity for Reddit — Custom APK Builder

A self-contained Python script that builds [Infinity for Reddit](https://github.com/Docile-Alligator/Infinity-For-Reddit) from source with your own Reddit API credentials. No pre-installed JDK or Android SDK required — everything is downloaded automatically.

## Prerequisites

- **Python 3.7+**
- **Git** (must be in PATH)
- **Windows** (the script downloads Windows-specific JDK and Android SDK binaries)

## Quick Start

```bash
git clone https://github.com/YOUR_USERNAME/infinity-build.git
cd infinity-build
python build_infinity.py
```

On first run, the script will:
1. **Prompt you for your Reddit API credentials** and save them to a local `.env` file (gitignored)
2. **Download JDK 17 and Android SDK** (one-time, ~500MB)
3. **Show all available Infinity versions** and let you pick which one to build
4. **Build and sign the APK** — output will be `Infinity-<version>.apk`

## Getting a Reddit API Token

1. Go to [https://www.reddit.com/prefs/apps](https://www.reddit.com/prefs/apps)
2. Click **"create another app..."**
3. Select **"installed app"**
4. Set redirect URI to `http://127.0.0.1`
5. Copy the token shown under the app name (e.g. `CRR4Gs...`)

## Project Structure

```
infinity-build/
├── build_infinity.py   # The build script (this is the only file you need)
├── .env                # Your credentials (auto-created, gitignored)
├── .gitignore
├── README.md
├── jdk17/              # Auto-downloaded JDK (gitignored)
├── android_sdk/        # Auto-downloaded Android SDK (gitignored)
├── Infinity-For-Reddit/# Cloned source repo (gitignored)
└── Infinity-*.apk      # Built APK output (gitignored)
```

## Re-running

Just run `python build_infinity.py` again. The JDK and SDK are cached locally, so subsequent builds are much faster. You can pick a different version each time.

## Resetting Credentials

Delete the `.env` file and run the script again — it will prompt you for new credentials.
