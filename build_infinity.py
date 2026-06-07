import os
import sys
import subprocess
import shutil
import re
import urllib.request
import zipfile
import stat

# ==========================================
# CONFIGURATION
# ==========================================
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
ENV_FILE = os.path.join(SCRIPT_DIR, ".env")

def load_config():
    """Load credentials from .env file, or prompt user to create one."""
    config = {}
    
    if os.path.exists(ENV_FILE):
        with open(ENV_FILE, "r") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    key, _, value = line.partition("=")
                    config[key.strip()] = value.strip().strip("'\"")
    
    api_token = config.get("API_TOKEN", "")
    reddit_username = config.get("REDDIT_USERNAME", "")
    
    if not api_token or not reddit_username:
        print("=" * 60)
        print("  First-time setup: Reddit API credentials needed")
        print("=" * 60)
        print()
        print("  To get a Reddit API token:")
        print("  1. Go to https://www.reddit.com/prefs/apps")
        print("  2. Create an 'installed app' (not web/script)")
        print("  3. Copy the token shown under the app name")
        print()
        
        try:
            if not api_token:
                api_token = input("  Enter your Reddit API Token: ").strip()
            if not reddit_username:
                reddit_username = input("  Enter your Reddit Username: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nSetup cancelled.")
            sys.exit(0)
        
        if not api_token or not reddit_username:
            print("\n[ERROR] Both API token and username are required.")
            sys.exit(1)
        
        # Save to .env
        with open(ENV_FILE, "w") as f:
            f.write("# Reddit API credentials for Infinity build\n")
            f.write(f"API_TOKEN={api_token}\n")
            f.write(f"REDDIT_USERNAME={reddit_username}\n")
        print(f"\n  Credentials saved to .env (this file is gitignored)\n")
    
    return api_token, reddit_username

API_TOKEN, YOUR_REDDIT_USERNAME = load_config()
USER_AGENT = f"android:personal-app:0.0.1 (by /u/{YOUR_REDDIT_USERNAME})"
REDIRECT_URI = 'http://127.0.0.1'

REPO_URL = "https://github.com/Docile-Alligator/Infinity-For-Reddit"
REPO_DIR = os.path.join(SCRIPT_DIR, "Infinity-For-Reddit")
KEYSTORE_URL = "https://github.com/TanukiAI/Infinity-keystore/raw/main/Infinity.jks"
KEYSTORE_FILE = os.path.join(SCRIPT_DIR, "Infinity.jks")

# Dependency URLs (Windows)
JDK_URL = "https://github.com/adoptium/temurin17-binaries/releases/download/jdk-17.0.10%2B7/OpenJDK17U-jdk_x64_windows_hotspot_17.0.10_7.zip"
ANDROID_CMDLINE_TOOLS_URL = "https://dl.google.com/android/repository/commandlinetools-win-11479366_latest.zip"
ANDROID_CMDLINE_TOOLS_URL = "https://dl.google.com/android/repository/commandlinetools-win-14742923_latest.zip"

JDK_DIR = os.path.join(SCRIPT_DIR, "jdk17")
ANDROID_SDK_DIR = os.path.join(SCRIPT_DIR, "android_sdk")

def run_command(command, cwd=None, exit_on_error=True, env=None):
    print(f"Running: {command}")
    process = subprocess.Popen(command, shell=True, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace', bufsize=1, env=env)
    for line in process.stdout:
        try:
            print(line.strip())
        except UnicodeEncodeError:
            print(line.strip().encode('ascii', 'replace').decode('ascii'))
    
    process.wait()
    rc = process.returncode
    if rc != 0 and exit_on_error:
        print(f"\n[ERROR] Command failed with return code {rc}")
        sys.exit(rc)
    return rc

def download_and_extract(url, extract_to, desc="Archive"):
    zip_path = os.path.join(SCRIPT_DIR, "temp_download.zip")
    print(f"Downloading {desc} from {url}...")
    urllib.request.urlretrieve(url, zip_path)
    print(f"Extracting {desc} to {extract_to}...")
    with zipfile.ZipFile(zip_path, 'r') as zip_ref:
        zip_ref.extractall(extract_to)
    os.remove(zip_path)
    print(f"{desc} extracted successfully.\n")

def setup_environment():
    print("Setting up build environment (Portable JDK & Android SDK)...")
    env = os.environ.copy()
    
    # Git
    if not shutil.which("git"):
        print("[ERROR] 'git' is not installed or not in PATH. Please install Git for Windows.")
        sys.exit(1)
        
    # JDK 17 Setup
    jdk_home = None
    if os.path.exists(JDK_DIR):
        # find the actual jdk folder inside
        for item in os.listdir(JDK_DIR):
            if item.startswith("jdk-"):
                jdk_home = os.path.join(JDK_DIR, item)
                break
                
    if not jdk_home:
        download_and_extract(JDK_URL, JDK_DIR, "OpenJDK 17")
        for item in os.listdir(JDK_DIR):
            if item.startswith("jdk-"):
                jdk_home = os.path.join(JDK_DIR, item)
                break
                
    if not jdk_home:
        print("[ERROR] Failed to locate JDK after extraction.")
        sys.exit(1)
        
    print(f"Using JAVA_HOME: {jdk_home}")
    env["JAVA_HOME"] = jdk_home
    
    # Android SDK Setup
    cmdline_tools_dir = os.path.join(ANDROID_SDK_DIR, "cmdline-tools", "latest")
    if not os.path.exists(os.path.join(cmdline_tools_dir, "bin", "sdkmanager.bat")):
        temp_cmd_dir = os.path.join(ANDROID_SDK_DIR, "cmdline-tools", "temp")
        download_and_extract(ANDROID_CMDLINE_TOOLS_URL, temp_cmd_dir, "Android Command Line Tools")
        
        # Move extracted 'cmdline-tools' content to 'latest'
        extracted_folder = os.path.join(temp_cmd_dir, "cmdline-tools")
        os.makedirs(os.path.dirname(cmdline_tools_dir), exist_ok=True)
        shutil.move(extracted_folder, cmdline_tools_dir)
        shutil.rmtree(temp_cmd_dir)

    print(f"Using ANDROID_HOME: {ANDROID_SDK_DIR}")
    env["ANDROID_HOME"] = ANDROID_SDK_DIR
    env["ANDROID_SDK_ROOT"] = ANDROID_SDK_DIR
    
    # We will let Gradle automatically accept licenses and download tools.
    # To do this, we just need to ensure the licensing folder has accepted hashes.
    # However, Gradle requires the licenses folder in ANDROID_SDK_DIR.
    # Instead of fighting sdkmanager pipes on Windows, we'll write the license hashes manually.
    
    licenses_dir = os.path.join(ANDROID_SDK_DIR, "licenses")
    os.makedirs(licenses_dir, exist_ok=True)
    
    with open(os.path.join(licenses_dir, "android-sdk-license"), "w") as f:
        f.write("\n84831b9409646a918e30573bab4c9c91346d8abd\n504667f4c0de7af1a06de9f4b1727b84351f2910\n24333f8a63b6825ea9c5514f83c2829b004d1fee")
    with open(os.path.join(licenses_dir, "android-sdk-preview-license"), "w") as f:
        f.write("\n84831b9409646a918e30573bab4c9c91346d8abd")
    
    return env

def modify_readonly(func, path, exc_info):
    """Callback for shutil.rmtree to remove readonly files"""
    os.chmod(path, stat.S_IWRITE)
    func(path)

def fetch_available_versions():
    """Fetch all available releases from GitHub and return them as a list of dicts."""
    import json
    print("Fetching available versions from GitHub...")
    
    all_releases = []
    page = 1
    while True:
        url = f"https://api.github.com/repos/Docile-Alligator/Infinity-For-Reddit/releases?per_page=100&page={page}"
        req = urllib.request.Request(url)
        req.add_header("User-Agent", "Infinity-Build-Script")
        try:
            with urllib.request.urlopen(req) as response:
                data = json.loads(response.read().decode('utf-8'))
                if not data:
                    break
                all_releases.extend(data)
                page += 1
        except Exception as e:
            print(f"[ERROR] Failed to fetch releases: {e}")
            sys.exit(1)
    
    if not all_releases:
        print("[ERROR] No releases found on GitHub.")
        sys.exit(1)
    
    return all_releases

def prompt_version_selection(releases):
    """Display available versions and prompt the user to pick one."""
    # Reverse so oldest is first, latest is at the bottom
    releases = list(reversed(releases))
    print(f"\n{'='*60}")
    print(f"  Available Versions ({len(releases)} releases)")
    print(f"{'='*60}")
    print(f"  {'#':<5} {'Tag':<20} {'Type':<12} {'Published':<12}")
    print(f"  {'-'*5} {'-'*20} {'-'*12} {'-'*12}")
    
    for i, release in enumerate(releases):
        tag = release.get("tag_name", "unknown")
        is_prerelease = release.get("prerelease", False)
        is_draft = release.get("draft", False)
        published = release.get("published_at", "")[:10]  # YYYY-MM-DD
        
        if is_draft:
            release_type = "Draft"
        elif is_prerelease:
            release_type = "Beta/Pre"
        else:
            release_type = "Stable"
        
        marker = " *" if i == len(releases) - 1 else ""
        print(f"  {i+1:<5} {tag:<20} {release_type:<12} {published:<12}{marker}")
    
    print(f"{'='*60}")
    print("  * = latest release")
    print()
    
    while True:
        try:
            choice = input(f"Select a version to build [1-{len(releases)}] (default: {len(releases)}): ").strip()
            if choice == "":
                return releases[-1]
            idx = int(choice) - 1
            if 0 <= idx < len(releases):
                return releases[idx]
            else:
                print(f"  Invalid choice. Please enter a number between 1 and {len(releases)}.")
        except ValueError:
            print(f"  Invalid input. Please enter a number between 1 and {len(releases)}.")
        except (EOFError, KeyboardInterrupt):
            print("\nBuild cancelled.")
            sys.exit(0)

def fetch_source():
    releases = fetch_available_versions()
    selected = prompt_version_selection(releases)
    
    selected_tag = selected.get("tag_name")
    release_type = "Beta/Pre-release" if selected.get("prerelease") else "Stable"
    print(f"\nSelected: {selected_tag} ({release_type})")
    print(f"Building version: {selected_tag}\n")

    if not os.path.exists(REPO_DIR):
        print(f"Cloning Infinity-For-Reddit repository (shallow clone at {selected_tag})...")
        run_command(f"git clone --depth 1 --branch {selected_tag} {REPO_URL} {REPO_DIR}")
    else:
        print("Repository already exists. Resetting to the target tag...")
        run_command(f"git fetch --depth 1 origin tag {selected_tag}", cwd=REPO_DIR)
        run_command("git reset --hard FETCH_HEAD", cwd=REPO_DIR)
    
    return selected_tag
        
def configure_api_keys():
    print("\nConfiguring API Keys...")
    apiutils_file = os.path.join(REPO_DIR, "app", "src", "main", "java", "ml", "docilealligator", "infinityforreddit", "utils", "APIUtils.java")
    
    if not os.path.exists(apiutils_file):
        print(f"[ERROR] Could not find APIUtils.java at {apiutils_file}")
        sys.exit(1)

    with open(apiutils_file, "r", encoding="utf-8") as f:
        code = f.read()
        
    code = code.replace("NOe2iKrPPzwscA", API_TOKEN)
    code = code.replace("infinity://localhost", REDIRECT_URI)
    code = re.sub(r'public static final String USER_AGENT = ".*?";', f'public static final String USER_AGENT = "{USER_AGENT}";', code)
    
    with open(apiutils_file, "w", encoding="utf-8") as f:
        f.write(code)
    print("APIUtils.java configured.")

def setup_keystore():
    print("\nSetting up keystore...")
    keystore_path = os.path.abspath(KEYSTORE_FILE)
    
    if not os.path.exists(keystore_path):
        print("Downloading Infinity.jks...")
        urllib.request.urlretrieve(KEYSTORE_URL, keystore_path)
    
    build_gradle_file = os.path.join(REPO_DIR, "app", "build.gradle")
    
    with open(build_gradle_file, "r", encoding="utf-8") as f:
        code = f.read()

    # Normalize line endings to avoid regex issues on Windows
    code = code.replace('\r\n', '\n')
    
    if "signingConfigs {" not in code:
        # Replace Windows backslashes with forward slashes for Gradle
        gradle_keystore_path = keystore_path.replace('\\', '/')
        
        signing_config = f"""    signingConfigs {{
        release {{
            storeFile file("{gradle_keystore_path}")
            storePassword "Infinity"
            keyAlias "Infinity"
            keyPassword "Infinity"
        }}
    }}
    buildTypes {{"""
        code = code.replace('    buildTypes {', signing_config)
        
        # Inject signingConfig into release buildType
        release_block = """    buildTypes {
        release {
            signingConfig signingConfigs.release"""
        code = code.replace('    buildTypes {\n        release {', release_block)

    # Disable lint errors that might stop the build
    if "baseline = file" not in code:
        lint_block = """    lint {
        disable 'MissingTranslation'
        baseline = file("lint-baseline.xml")
    }"""
        code = code.replace("    lint {\n        disable 'MissingTranslation'\n    }", lint_block)

    with open(build_gradle_file, "w", encoding="utf-8") as f:
        f.write(code)
    print("build.gradle configured.")

def build_apk(env, version_tag):
    print("\nBuilding APK...")
    gradlew_cmd = "gradlew.bat" if os.name == 'nt' else "./gradlew"
    
    print("Updating Lint Baseline...")
    run_command(f"{gradlew_cmd} updateLintBaseline", cwd=REPO_DIR, exit_on_error=False, env=env)
    
    print("\nAssembling Release APK...")
    run_command(f"{gradlew_cmd} assembleRelease", cwd=REPO_DIR, env=env)
    
    apk_source = os.path.join(REPO_DIR, "app", "build", "outputs", "apk", "release", "app-release.apk")
    apk_dest = os.path.join(SCRIPT_DIR, f"Infinity-{version_tag}.apk")
    
    if os.path.exists(apk_source):
        shutil.copy(apk_source, apk_dest)
        print(f"\n========================================================")
        print(f"[SUCCESS] APK created and copied to: {os.path.abspath(apk_dest)}")
        print(f"========================================================\n")
    else:
        print(f"\n[ERROR] Output APK not found at {apk_source}")

def main():
    print(f"Starting build process for Infinity (User: {YOUR_REDDIT_USERNAME})...")
    
    env = setup_environment()
    version_tag = fetch_source()
    configure_api_keys()
    setup_keystore()
    build_apk(env, version_tag)

if __name__ == "__main__":
    main()
