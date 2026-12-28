# The Oracle

A little fortune-telling photo booth for New Year. Tap in your birthday, choose what you want more of, strike a pose, and a thermal printer hands you a long receipt with your photo and your 2027.

It runs on a Raspberry Pi and works without WiFi. The horoscopes are about work and ideas, made for an office or startup party.

<p>
<img src="images/demo.webp" width="270" alt="A guest picks a wish, the camera counts down and the receipt prints">
<img src="images/booth.jpg" width="428" alt="The Oracle on a desk: small touchscreen, thermal printer and a power bank">
</p>

[Watch the clip as a video](images/demo.mp4) (12 seconds, no sound, printing sped up)

![Sample receipt: photo, sign, theme of the year, dates, three things to do, QR code](images/receipt.jpg)

**[See a sample results page](https://lisawlf.com/oracle/#07121522176727)**, which is what guests get when they scan the QR code.

## What happens

1. A guest taps their birthday and picks a wish: Focus, Courage, Growth or Calm.
2. The camera counts down and takes a photo.
3. The printer prints about 40 cm of future: photo, star sign, theme of the year, two dates, three things to do and a person to have coffee with.
4. The guest writes their number one wish on the back.
5. The QR code opens a longer reading on their phone.

![The touchscreen](images/screens.png)

## Try it on your computer first

You don't need a Raspberry Pi for this. It uses a fake camera and saves prints as pictures in `test_prints/`. You need macOS or Linux and Python 3.11 or newer.

```bash
git clone https://github.com/lisawlf/the-oracle-raspberry-pi-project.git
cd the-oracle-raspberry-pi-project
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python oracle.py --fake --windowed
```

Press Esc to quit. To make one sample receipt as `preview.png`:

```bash
.venv/bin/python preview.py
```

## What you need

| Part | What I used | Good to know |
| --- | --- | --- |
| Computer | Raspberry Pi 3B+ | Other models with a camera and display connector should work, but I haven't tried them. A Pi 5 needs different ribbon cables. |
| Screen | Hosyond 5" DSI touchscreen, 800 x 480 | |
| Camera | Freenove 8 MP, IMX219, 120° lens | A wide lens helps when people stand close. |
| Printer | NetumScan NS1809DD, 58 mm, USB | Any 58 mm printer that understands ESC/POS and has 384 dots per line should work. |
| Paper | 57 mm thermal paper rolls | One reading uses about 40 cm. |
| Power | 5 V power supply made for your Pi | A weak one causes restarts. A power bank works too, as in the photo. |
| Memory card | microSD, 64 GB | 32 GB is enough. |
| Extras | USB mouse and keyboard for the setup, pens for the wishes | |

## Build it

### 1. Prepare the memory card

Use [Raspberry Pi Imager](https://www.raspberrypi.com/software/) and choose **Raspberry Pi OS (64-bit)** with desktop. In the settings, enter a user name, a password and your WiFi, and turn on SSH if you want to work from another computer.

### 2. Connect everything

Keep the power **unplugged** while you connect the ribbon cables for the camera and screen. If the screen stays black later, a cable that is loose or the wrong way round is the most likely reason.

### 3. Install

On the Pi, open a terminal and run:

```bash
git clone https://github.com/lisawlf/the-oracle-raspberry-pi-project.git ~/oracle
```

```bash
bash ~/oracle/install.sh
```

```bash
sudo reboot
```

The Oracle now opens by itself whenever the Pi gets power. From here on it needs no internet.

<details>
<summary>The screen or camera isn't found</summary>

Many displays and cameras are detected automatically. Mine weren't. I added these lines to the end of `/boot/firmware/config.txt` and restarted. They are for the parts in the table above, so check the instructions for yours, and make a copy of the file first.

```
camera_auto_detect=0
display_auto_detect=0
dtoverlay=imx219
dtoverlay=vc4-kms-dsi-7inch
```

If the file already has lines that start with `camera_auto_detect` or `display_auto_detect`, change those instead.

</details>

### 4. Add the QR code (optional)

Without this step, receipts have no QR code and everything else works.

1. Fork this repository on GitHub.
2. In your fork, open **Settings → Pages**, choose **Deploy from a branch**, then `main` and `/docs`.
3. Put your page address into `config.toml` on the Pi, with the `/` at the end:
   ```toml
   page_url = "https://YOUR-NAME.github.io/the-oracle-raspberry-pi-project/"
   ```
4. Run `./restart.sh` and scan a test print.

The reading is packed into the QR link, so the page needs no server and the Pi needs no internet.

## Make it yours

| I want to change | Do this |
| --- | --- |
| Horoscopes and tips | Edit `texts.toml` |
| Colours, buttons, countdown, photo brightness | Edit `config.toml` |
| Layout of the receipt | Edit `receipt.py` |
| Look of the results page | Edit `page_template.html` |
| Name and link at the end of the results page | Edit `[page]` in `config.toml` |

After a change, run `./restart.sh` on the Pi. If you changed texts or the page, also run `python3 build_page.py` and publish the new `docs` folder.

Once receipts are out in the world, don't add, remove or reorder entries in `texts.toml`. The QR codes point to positions in those lists. Changing the wording is fine.

**The title font.** The photos show Seratonin, which can't be shared here because of its licence. The project comes with Great Vibes ([sample](images/receipt-default-font.png)). If you have Seratonin, put the font file into `assets/fonts/` and it's used automatically.

### Another year

The moon, Mercury and Jupiter dates are astronomy for 2027 (Vienna time), so a new year needs new ones:

- `texts.toml`: `new_moon` and `full_moon` for each sign, and mentions of 2027
- `fortune.py`: `YEAR`, `JUPITER_MOVES`, `RETROGRADES` and `NEW_MOONS`
- `page_template.html`: Jupiter's sign (the line with `const house`), its date, and mentions of 2027
- `receipt.py`, `oracle.py` and `config.toml`: mentions of 2027

## Privacy

- Birthdays are never saved. They're forgotten when the next person starts.
- Photos are not saved unless you set `save_photos = true`. If you do, tell your guests.
- The QR link contains the star sign and theme, but no name, photo or birthday.

## If something goes wrong

| Problem | Try this |
| --- | --- |
| Strange characters halfway through a print | The printer gets data too fast. Raise `chunk_delay` in `config.toml`, for example to `0.12`. |
| "Printer not connected" | Check that it's switched on and plugged in. After the first installation, restart the Pi once. |
| Lines look squashed or cut | Let the paper run out freely and don't hold it while it prints. |
| Faces are too dark | Raise `brightness` in `config.toml`. |
| Black screen | Unplug the power and reseat the ribbon cable. |
| The Pi restarts by itself | Use a stronger power supply and check the plug. |
| Anything else | Look into `oracle.log`. |

To stop it from opening at power-on, run `./autostart.sh off`. Shut the Pi down properly before you unplug it: `sudo poweroff`.

## How it works

| File | Job |
| --- | --- |
| `oracle.py` | The touchscreen app |
| `fortune.py` | Turns birthday and wish into a reading |
| `receipt.py` | Draws the receipt |
| `printer.py`, `camera.py` | Talk to the hardware |
| `build_page.py` | Builds the results page in `docs/` |
| `tests/test_oracle.py` | Checks everything without a Pi |

The theme of the year is numerology: add the digits of day, month and 2027 until one is left. The rest is optimism.

## Credits

Made by [Lisa Wolf](https://lisawlf.com) with Claude Code. If you build one, I'd love to see it: open an issue and add a photo.

The code and texts are under the [MIT License](LICENSE), so you can use, change and share them. Included work by others keeps its own licence: [JetBrains Mono](assets/fonts/OFL-JetBrainsMono.txt) and [Great Vibes](assets/fonts/OFL-GreatVibes.txt) (SIL Open Font License) and [Segno](segno/LICENSE) by Lars Heuer (BSD).
