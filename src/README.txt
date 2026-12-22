THE WORKSHOP

You have unzipped a picture. Or a game, or a booklet; it depends on the name it
had. All of that file was made by the programs in this folder, and they can do
it again:

    python3 .                 make the file, and say its number
    python3 . --faces DIR     put it in DIR under each of its ten names
    python3 . --map           say who reads which bytes of it
    python3 . --ask PATH      say how many faces other files have

Python 3.8 or later will do. There is nothing to install. More about it, in
more words: https://github.com/rayhandestian/dasamuka

    __main__.py    the puppeteer, who calls all the others
    ask.py         how to tell how many faces a file has
    forge/         the tools: a compressor, writers for PNG, PDF, ZIP and
                   ISO 9660, assemblers for the Game Boy, the 8086 and the
                   Java machine, a rasteriser, and layout.py, which decides
                   where every byte of the file goes. Start reading there
    art/           the drawings, and the letters of the headings
    game/          the game: assembly, tiles, tunes
    stage/         the web page, a Game Boy and a small PC for it to run
    booklet/       the booklet, and how to break its lines
    tale/          the tale, in English and Indonesian
    boot/          the program on the disc
    herald/        the picture for terminals
    duta/          the Java program and the Minecraft plugin

What is not source was made from it, and is here because one of the faces looks
for it here: game.gb, stage.html, map.json, transcript.txt, the class files and
pictures in duta/, the pages in tale/, mimetype, META-INF/.

I am the ninth face, the workshop. My letter is JA:

      ▟████▙▖  ▄▟██████▌ 
     ▐██  ▜██ ▐█▛ ▄▄█▀▀▘ 
     ▐██  ▐██ ▐████▄▄▄   
     ▐██  ▐██▖ ██▖ ▝▀██▖ 
      ▀██▘ ▀███████  ██▌ 
