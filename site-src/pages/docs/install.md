# Install kpack

kpack is one Python file. Download it, run it, and it does the rest.

## What you need

- **Python 3.11 or newer.** Check with `python3 --version`.
- **Android Studio.** It brings the Android SDK, a JDK and the emulator. [Download it](https://developer.android.com/studio), open it once and let it finish setting up.
- **At least one AVD** (a virtual phone). In Android Studio, go to **Tools > Device Manager** and create one.

You don't need to open Android Studio again unless you want to.

## Try it without installing

```shell
wget {{download}}
python3 kpack.pyz doctor
```

macOS doesn't include `wget`, so use `curl` there:

```shell
curl -LO {{download}}
python3 kpack.pyz doctor
```

`doctor` checks your SDK, JDK and AVDs, and tells you what is missing.

## Add the kpack command

On macOS or Linux, put the file in a folder on your path and make it executable:

```shell
mkdir -p ~/.local/bin
curl -L -o ~/.local/bin/kpack {{download}}
chmod +x ~/.local/bin/kpack
kpack --version
```

If the shell says `command not found`, add the folder to your path. For zsh, the default on macOS:

```shell
echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.zshrc
source ~/.zshrc
```

On Windows, download the file and run it with Python:

```shell
curl.exe -LO {{download}}
py kpack.pyz doctor
```

> kpack is tested on macOS. Linux and Windows are supported in the code but have not been tested yet.

## Check the download

Version {{version}} has this SHA-256 checksum:

```
{{checksum}}
```

Compare it with the file you downloaded:

```shell
curl -LO {{download}}.sha256
shasum -a 256 -c kpack.pyz.sha256
```

## Update or remove

To update, download the file again. To remove kpack, delete it. Build files live in a `.kpack` folder inside each app, and you can delete those at any time.

## If something is missing

| Message | What to do |
| --- | --- |
| Android SDK not found | Open Android Studio once, or set `ANDROID_HOME` to your SDK folder. |
| No JDK 17-25 found | Install Android Studio, or set `KPACK_JAVA_HOME` to a JDK folder. |
| No AVDs installed | Create one in **Tools > Device Manager**. |
| kpack needs Python 3.11 or newer | Install a current Python from [python.org](https://www.python.org/downloads/). |
