# Glacier Line in Unreal Engine 5.9

This folder is the game project. The models, pictures, sounds and rules lie beside it in plain files.
One script turns all of them into a finished Unreal project on your PC.

**Nobody has tried this in Unreal yet.** The files were made on a computer without Unreal. The scripts
were tested there against a stand in for the editor. If something goes wrong on your PC, that is not
your fault: the script says what is missing, and you can start it again as often as you like.

## What you need

| | |
| --- | --- |
| Windows | 10 or 11, 64 bit |
| Memory | 32 GB, more is better |
| Graphics card | with ray tracing (DirectX 12) and at least 8 GB, better 12 GB or more |
| Disk | an SSD with about 200 GB free. Most of that is for Unreal itself |
| Internet | the script fetches about 480 photographs of stone, wood, cloth and plants, about 18 GB in total. Each one is deleted again as soon as Unreal has taken it in |

## The short way: one line

Right click on the Start button, choose *Terminal (Admin)* or *PowerShell (Admin)*, say *Yes*, and paste
this line. It looks at the PC, installs Git, the build tools of Microsoft and the Epic Games Launcher,
fetches the game, builds it, makes all pictures, materials and models, and opens it in Unreal.

```
irm https://raw.githubusercontent.com/veeethefirstofhisname/BlackHoleeee/claude/practical-heisenberg-apc1qb/glacier-line/game/unreal/setup_pc.ps1 | iex
```

Two things only you can do: say *Yes* when Windows asks whether an installer may change something, and
log in to the window of Epic Games when the script asks for it. It then waits for Unreal and goes on by
itself. You can stop it and paste the same line again at any time, what is ready is left alone.
What it does stands in `setup_pc.ps1`, what it said in `C:\GlacierLine\setup.log`. If it stops because
something is wrong, it copies a short report for you: open the chat with Claude on this PC, press
Ctrl + V and send it. The same text lies in `C:\GlacierLine\report.txt`.

On a **rented PC**: set it so that it does not switch itself off while this works, and switch it off
yourself when you are finished. Making everything needs about 60 GB of free disk. With less than 30 GB
the script fetches only the source and builds it, which is enough to see whether the C++ part compiles.
Make the disk bigger, paste the same line again, and the rest follows.

The rest of this page is the same by hand, step by step, and help when something goes wrong.

## Install by hand (only once)

1. **Unreal Engine 5.9.** Get the Epic Games Launcher from unrealengine.com. In it: *Unreal Engine*,
   *Library*, the **+** beside *Engine Versions*, choose 5.9, *Install*.
2. **Visual Studio 2026** (the free Community edition is enough). It builds the parts of the game that
   are written in C++. In its installer tick **Desktop development with C++** and
   **Game development with C++**. Then open *Individual components* and also tick the build tools
   **v14.50** for x64/x86: Unreal 5.9 does not work with the newer 14.51 that comes by itself.
3. **Git for Windows** from git-scm.com. Then open the Start menu, type `cmd`, press Enter, and copy
   these three lines into the black window. They fetch only the game, not the film and the page:

   ```
   git clone --depth 1 --filter=blob:none --sparse -b claude/practical-heisenberg-apc1qb https://github.com/veeethefirstofhisname/BlackHoleeee C:\gl
   cd /d C:\gl
   git sparse-checkout set --no-cone /glacier-line/game/ /glacier-line/unreal/people.zip
   ```

   Later, when this work has moved into the main branch, leave `-b` and the name after it out.
   Keep the name of the folder as short as this one. Windows has trouble with very long paths.

## Set up: three commands

Open the Start menu, type `cmd`, press Enter. A black window opens. Copy these two lines into it first.
If you installed Unreal or the game in another place, change the paths.

```
set UE=C:\Program Files\Epic Games\UE_5.9
set GAME=C:\gl\glacier-line\game\unreal\GlacierLine.uproject
```

**1. Build the C++ part.** At the end it has to say `Succeeded`.

```
"%UE%\Engine\Build\BatchFiles\Build.bat" GlacierLineEditor Win64 Development -Project="%GAME%" -WaitMutex
```

**2. Make everything else.** Close the project in Unreal first if it is open. No window of Unreal
appears, only lines of text. The part after the `|` shows only the lines that matter.

```
"%UE%\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" "%GAME%" -run=pythonscript -script="gl_setup.py all" -AllowCommandletRendering -unattended -stdout -FullStdOutLogOutput | findstr /i "glacier LogGlImport error"
```

The first lines come after a minute or more. When it is finished, look for the last line with
`GLACIER LINE` in capital letters:

- `GLACIER LINE READY` means that everything is there.
- `GLACIER LINE NOT READY: 3 of 171 pictures, ...` says what is missing. Start the same command again.

**3. Open the project and play.**

```
"%UE%\Engine\Binaries\Win64\UnrealEditor.exe" "%GAME%"
```

Press the green Play button at the top, or Alt + P. Esc ends the game, P is the pause menu. The first start takes long,
because Unreal prepares thousands of small programs for your graphics card (a number counts down at the
bottom right). Until that is finished, things can look grey or jerky.

## What the second command does

| Step | What happens | Where the result lies |
| --- | --- | --- |
| data | copies the lines of railway and roads, the valley and the story | `Content\Data` |
| pictures | fetches the photographs, checks each one, makes textures of them | `Content\World\Pictures` |
| looks | makes the materials: rock, varnish, leaves, water | `Content\World\Looks` |
| models | makes about 4100 meshes: land, forest, houses, bridges, trains, cars | `Content\World\Models` |
| people | makes the driver and the passengers | `Content\World\Models\people` |
| sounds | takes the sounds in | `Content\World\Sounds` |
| level | makes the map of the valley | `Content\Maps` |
| check | counts everything and writes a report | `Saved\gl_report.json` |

**How long it takes is not known yet.** Pictures, materials and models are the big ones. Every few
seconds a line says how far a step is and about how many minutes it still needs. As long as the
processor works (Ctrl + Shift + Esc shows it), let it run, also when no new line comes for some minutes.

## If something stops

**Start the second command again.** What is ready stays, and it goes on from there. You can also close
the window in the middle of the work and start again later.

| What the text says | What to do |
| --- | --- |
| a picture could not be fetched | Check the internet and start again. Only missing pictures are fetched. |
| the server has no such picture | Its address has changed. The game works without it, but that surface looks grey. The addresses stand in `game\looks\pictures.json`. |
| the C++ part of the project is not there | The first command did not end with `Succeeded`. Read its first red or `error` line. |
| the build asks for a version of MSVC or of the Windows SDK | Open the *Visual Studio Installer*, *Modify*, *Individual components*, tick the version it names, start again. |
| the memory of the computer is full | Close other programs, start again. It goes on where it was. |
| the text of a material does not compile | The rest works, this one thing looks grey or chequered. The lines after it in the log say why. |
| something ended the whole program twice | It is left out, so that the rest gets ready. It gets a new chance by itself when its file or the program has changed. `models again` tries it at once, see below. |
| the map could not be made | Open the project (third command) and run the steps `level check` inside it, see below. |
| Unreal closes without a word | Start again. If it closes at the same place a third time, keep the log. |

The whole story of a run is in `Saved\Logs\GlacierLine.log`, everything that is missing with its name in
`Saved\gl_report.json`. These two files are what somebody needs who wants to help you.

## Single steps

Instead of `all` you can name one or several steps in the second command:

```
-script="gl_setup.py pictures looks"        only these two
-script="gl_setup.py check"                 only count what is there
-script="gl_setup.py models again"          make all models new, also those that are ready
```

When files in `game\data`, `story`, `looks`, `models` or `sounds` have changed, for example after
`git pull`, start the second command again. It finds what is new and makes only that. If something in
`Source` has changed, start the first command before it.

To begin from nothing, close Unreal and delete `Content\World`, `Content\Data`, `Content\Maps` and
`Saved`. The pictures are then fetched again as well.

**Inside the open editor.** Save your work first, because the map may be opened anew. Choose *Window*,
*Output Log*, and type into the box at its foot:

```
py gl_setup.py level check
```

A bar shows the progress. *Cancel* stops after the thing that is being made, and the same command goes
on from there. While it works, the editor does not answer.

## The finished game as a program

When the game runs in the editor, this makes a folder that you can copy to another PC. It takes long
the first time.

```
"%UE%\Engine\Build\BatchFiles\RunUAT.bat" BuildCookRun -project="%GAME%" -noP4 -platform=Win64 -clientconfig=Development -build -cook -stage -pak -archive -archivedirectory=C:\GlacierLine
```

The short way does the same with
`powershell -ExecutionPolicy Bypass -File C:\GlacierLine\game\glacier-line\game\unreal\setup_pc.ps1 -Steps pack`
(it then lies in `C:\GlacierLine\finished\Windows`), and with `-Steps play` in place of `-Steps pack` it
only starts the game in its own window, without the editor.

The game is then `C:\GlacierLine\Windows\GlacierLine.exe`. This one writes a log into
`C:\GlacierLine\Windows\GlacierLine\Saved\Logs`. When it runs well, the same line with `Shipping` in
place of `Development` makes the last one: faster, and without a log.

## Playing with friends

Without any setting it works in one house: the page *Play with friends* shows an address, and the others type it.

**Over the internet with a short code** (this is the way for rented PCs) the game needs five numbers from a free
developer account at Epic Games. You do this once. Your friends need no account and no numbers, only the finished game.

1. Go to dev.epicgames.com, log in, and make an *organization* if you have none (the name of your team, anything is fine).
2. In the Developer Portal choose *Create product* and call it Glacier Line. If it asks you to accept the terms
   of Epic Online Services, read them and accept.
3. Open the product, *Product Settings*, page *Clients*. First add a *client policy* and choose the type
   **Peer2Peer**. Then add a *client* and give it this policy. (If friends later read that the service does not
   accept the game, look at this policy: *Connect*, *Lobbies* and *P2P* have to be switched on.)
4. On your PC, open Notepad and write this, with your own numbers between the quotes. They stand on the page
   *Product Settings*: the ids of product, sandbox and deployment (take the sandbox *Live*, or *Dev* while you are
   trying it out, and the deployment that belongs to it), and the id and secret of the client you have just made.

   ```
   {
     "product id": "",
     "sandbox id": "",
     "deployment id": "",
     "client id": "",
     "client secret": ""
   }
   ```

5. Save it as `friends.json` in the folder `Content\Data` of the project: `C:\gl\glacier-line\game\unreal\Content\Data`, or
   `C:\GlacierLine\game\glacier-line\game\unreal\Content\Data` if you took the short way. In the window of Notepad choose *All files*, otherwise it becomes `friends.json.txt`.
6. Build again. The one line of the short way notices by itself that the numbers are new. With the single commands
   you have to tell the build once that something is new, in PowerShell:

   ```
   (Get-Item C:\gl\glacier-line\game\unreal\Source\GlacierLine\GlacierLine.Build.cs).LastWriteTime = Get-Date
   ```

   Then build again with the first command. Pack the game again if you use the finished program.

**Type these numbers only into this file on your own computer, never into a chat, a mail or a picture.** The file is not
saved in Git, and the script leaves it alone. It is a part of the finished game, that is how it is meant: the policy
only allows what a player may do. If you delete `Content\Data`, keep a copy of it.

Then: *Play with friends*, *New story together*. When the game has begun, press Esc (in the editor P): there stands the code, eight signs,
and a line that copies it. Your friends type it on the same page under *You go to them* and choose *Join*. Everybody needs the same
version of the game. If the code makes trouble while you build the game, rename the file and build again:
everything is then as before.

## For those who change something here

- `DESIGN.md` is the plan: names, axes, file formats, who does what.
- `TROUBLE.md` says what to change when the compiler, the scripts or the picture complain.
- `test/build.sh` compiles the C++ part without Unreal and plays it (Linux).
- `Content/Python` holds the scripts of the second command. `gl_setup.py` is the entry.
- `Source/GlacierLine` is the game, `Source/GlacierLineEditor` makes meshes out of the model files.
- `test/dry_pc.ps1` tries `setup_pc.ps1` with played installers (PowerShell 7, also on Linux).
- `test/dry_setup.py` runs the scripts without Unreal. It needs Python 3.11 or later and the file
  `unreal.py` that describes the Python interface of the editor (its first lines say where that comes
  from): `python test/dry_setup.py --stub unreal.py`
- The photographs are from Poly Haven and free for every use, see `../looks/CREDITS.md`.
