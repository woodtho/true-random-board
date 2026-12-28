"""The guide's words. build_guide.py turns this into the web page and the PDF."""
import drawings as D
from helpers import HERE, REPO, SITE, attempt, bands, do, note, photo, place, table

PARTS = []
R = lambda *n: [f"R{i}" for i in n]


def part(key, title, body, group=None):
    PARTS.append((key, title, body, group))


part("try", "Try the board", f"""<p class="lede">This is a working copy of the finished board. Switch it on, pick your dice and press ROLL.</p>
<div class="web">{(HERE / "sim.html").read_text(encoding="utf-8")}</div>
<p class="print"><b>On paper you can't press the buttons.</b> The working simulation is at {SITE}#try</p>
{note("What's real and what isn't", "The menus, the checks, the messages and the way numbers are picked are the board's own software, translated for a web page and compared with the original. The <b>noise is simulated</b>: your browser's random numbers stand in for the two transistors, and how loud they are is a guess.")}
<h3>Things to try</h3><ul><li><b>Hold WHAT</b> for a moment to jump from dice to plain numbers, again for dates and times, again for words and letters, and again for cards and games.</li><li>Deal yourself a hand: pick <b>CARD</b>, set <b>HOW MANY</b> to 5 and press ROLL. The next hand comes from what's left of the deck, even if you change HOW MANY. Press <b>MODIFY</b> for a new deck every time.</li><li>Ask a question, then roll the <b>8 BALL</b>.</li><li>Pick <b>WORD</b> for a drawing or guessing game. Pick <b>CODE</b>, and HOW MANY sets how long it is. <b>MODIFY</b> switches between capitals, small letters, both, and both with symbols.</li><li>Press <b>WHAT</b> until it says D20, press <b>MODIFY</b> once, then <b>ROLL</b>.</li><li>Set <b>HOW MANY</b> to 8 with a D6, for a fireball.</li>
<li>Choose <b>Break something</b>, then ROLL. The board refuses to give a number it can't trust.</li><li>Leave it alone for a minute, and it goes to sleep.</li></ul>""", "Start here")

part("watch", "Follow a roll", f"""<p class="lede">See what happens inside the board, from your finger to the screen. The signals follow the board's real copper tracks.</p>
<div class="web">{(HERE / "watch.html").read_text(encoding="utf-8")}</div>
<div class="print"><p><b>On paper nothing moves.</b> The moving version is at {SITE}#watch</p>{D.path()}</div>
{note("Slowed down, a lot", "Signals really cross the board in about a billionth of a second. The noise here is simulated, as in the simulation above. The number and the bits sent to the screen are worked out the way the real software does it.")}""")

part("random", "How the random numbers work", f"""<p class="lede">The short version: the board listens to electrical hiss that nobody can predict, scrambles what it hears, and turns that into a fair roll.</p>
<h3>Why not just let a computer pick?</h3><p>Computers follow instructions exactly. Ask one for a random number and it usually uses a recipe: start with a secret number, do some maths, and out comes something that <i>looks</i> random. Start with the same secret number and you get the same "random" list every time. For games that's normally fine, but it isn't true luck.</p>
<p>This board gets its luck from the real world instead.</p>
<h3>1. Make some noise</h3><p>A transistor is a tiny part that normally controls electricity. Here, two of them are connected <b>backwards</b>, so they block it, like a dam. Then 12 volts pushes on the dam until a little leaks through.</p>
<p>It doesn't leak smoothly. One electron gets loose, bumps others free, and those bump more, like a snowball starting an avalanche. Thousands of tiny avalanches start and stop at moments nobody can predict. Together they make a hiss, a bit like the sound of a radio between stations.</p>
<h3>2. Listen to it</h3>{D.hiss()}
<p>For every roll, the board takes <b>512 readings</b> from each transistor. It doesn't use old ones.</p>
<h3>3. Check it</h3><p>What if a part breaks, or the hiss is really just hum from the wall socket? The board checks that both hisses are loud enough, not stuck, not a regular wave, and not copies of each other. If something's wrong, it says so and shows <b>no number</b>.</p>
<h3>4. Mix it</h3><p>The hiss can't be predicted, but it isn't <i>even</i>. Middle readings come up more than very high or low ones, just as most people are near average height. A dice made straight from that would be unfair.</p>
<p>So all the readings go into a kind of maths blender called <b>SHA-256</b>. Change even one reading and everything that comes out changes. What comes out is spread evenly.</p>{D.mixing()}
<h3>5. Turn it into a roll</h3><p>The blender gives big numbers, from 0 to about 4.3 billion. To roll a D6, divide by 6 and look at the <b>remainder</b>. It's always 0, 1, 2, 3, 4 or 5. Add 1, and you have a dice.</p>
<p>Say the big number is 3,141,592,653. Divided by 6, that's 523,598,775 with <b>3 left over</b>. Add 1, and you rolled a <b>4</b>.</p>
<h3>6. Keep it fair</h3><p>There's one catch. Picture a blender that only gives 0 to 9:</p>{D.leftovers()}
<p>The real board does the same. A few of its 4.3 billion numbers don't share out evenly, so if one of those turns up, it's thrown away and the next is used.</p>
<h3>7. Forget it</h3><p>After each roll, the board wipes its readings and scrambles what's left in the blender in a way that can't be undone. When the screen goes to sleep, it forgets the last result too. Only a deck or a "no repeats" list still remembers what has come out.</p>
<h3>What about dates and times?</h3><p>They're just dice with a lot of sides. Number every day from 1 January 2000 to 31 December 2099 and you get 36,525 days. Roll a 36,525-sided dice and look up that day. Leap years are counted, so every date on that list has the same chance, even 29 February 2028.</p>
<p>A time is a 1,440-sided dice, because a day has 1,440 minutes. A date <i>and</i> time has 52,596,000 sides.</p>
<h3>What about minus numbers and huge ones?</h3><p>From −10 to 10 there are 21 numbers, counting 0. So it's a 21-sided dice, where 1 means −10 and 21 means 10.</p><p>A 16-digit number is too big for one roll, so the board rolls a 10-sided dice for each digit. The first digit is the exception: it can't be 0, so it uses a 9-sided dice.</p>
<h3>And words and codes?</h3><p>The same trick. The board has a numbered list of 2,938 words, so a random word is a 2,938-sided dice. A code uses a 36-sided dice for each character: 26 letters plus 10 digits. With capitals and small letters together it's a 62-sided dice, and with symbols too it's an 80-sided one.</p>
<h3>What about cards?</h3><p>A deck has to remember. Once the ace of spades is dealt, it can't come up again. So the first card is a 52-sided dice, the next is a 51-sided dice, and so on. The board rolls, then counts through the cards that are still in the deck. Every card left always has the same chance.</p><p>Lottery balls and names in a hat work the same way.</p>
<h3>Is it really random?</h3><p>As far as anyone knows, nobody can predict exactly when each avalanche will start. But "random" doesn't mean "no repeats": three 6s in a row will happen sometimes, and that's normal. The fair test is to roll many times and count. Try <b>Add 500 rolls</b> in the simulation.</p>
{attempt("DATE+TIME", "Roll a random date and time")}{attempt("WORD", "Roll a random word")}{attempt("CARD", "Deal a card")}""")

part("start", "Before you start", f"""<p class="lede">You'll build a battery-powered box that rolls dice and picks numbers using real electrical noise, not a computer's pretend randomness.</p>
{photo("case-exploded", "Exploded view: the lid with its keys, the finished circuit board, and the base", "The whole thing: a printed lid with its keys and slider, the circuit board, and a printed base. Four screws hold it together.")}
<h3>What the work is</h3><ul><li>Soldering about 60 parts. All have legs that go through holes, so it suits a beginner who takes their time.</li><li>A few checks with a multimeter.</li><li>Copying two files onto a small computer called a XIAO. No programming.</li><li>Printing seven small case parts.</li></ul>
{note("This design hasn't been built yet", "The circuit, the board, the software and the case have all been checked by computer, but nobody has built one yet. The meter checks in this guide are there to catch surprises, so please don't skip them.", "warn")}
<h3>Safety</h3><ul><li><b>The soldering iron</b> is about 350 °C. Use its stand, work in fresh air, and wash your hands afterwards.</li><li><b>Glasses on</b> when you cut legs. The ends fly.</li>
<li><b>The battery</b> can start a fire if it's shorted, pierced, bent or connected backwards. It goes in last, after its own check. Never use a puffy one, and don't leave it charging unattended.</li></ul>
<h3>Which way round</h3><p>In this guide, the <b>back</b> of the board is the edge with the green light, and the <b>front</b> is the edge with the buttons. All pictures show the board from above, front edge at the bottom.</p>""")

part("words", "Words used here", """<dl><dt>Leg</dt><dd>The bare wire on a part. It goes through a hole in the board.</dd><dt>Pin 1, the square hole</dt><dd>Parts that must go one way round have one <b>square</b> metal pad on the board. That's where pin 1 goes.</dd>
<dt>Socket</dt><dd>A holder you solder to the board, so the part itself can be pulled out again.</dd><dt>Trimmer</dt><dd>A small blue box with a brass screw. Turning the screw changes a setting.</dd><dt>GND</dt><dd>Ground: the minus side that everything shares.</dd>
<dt>R5, C2, U3 …</dt><dd>Each part's name, printed next to its place. R = resistor, C = capacitor, D = diode, Q = transistor, U = chip or module, J = plug, SW = switch.</dd></dl>""")

part("tools", "Tools and parts", f"""<h3>Tools</h3><ul><li>Soldering iron with a small tip, and thin solder</li><li>Multimeter</li><li>Small side cutters and tweezers</li><li>Small flat screwdriver, about 2.5 mm, for the trimmers</li><li>Hex key or screwdriver for the M3 screws</li>
<li>A computer, and a USB-C cable that carries <b>data</b></li><li>A 3D printer, or someone who has one, for the case</li></ul>
<h3>Parts</h3><p>Every part, how many, and where to buy it in Canada: <a href="shopping-list.pdf">the shopping list (PDF)</a>. For the case, add <b>four M3 heat-set inserts</b> (for a 4.1 mm hole, up to 6 mm long) and <b>four M3 × 10 screws</b>.</p>
{note("The 12 V converter", "The list says Murata NME0512SC. A <b>RECOM RO-0512S</b> has the same pins and size and works just as well. Whichever you buy, its pins must be in the order −Vin, +Vin, −Vout, +Vout.")}
<h3>Tell the resistors apart</h3><p>Kits marked 1% usually have five colour bands. If you're not sure, measure: set the meter to Ω and touch the two legs.</p>
{table(("Value", "How many", "Where", "Five bands (1%)", "Four bands (5%)"), [
    ("47 Ω", "1", "R5", bands("yellow", "violet", "black", "gold", "brown"), bands("yellow", "violet", "black", "gold")),
    ("100 Ω", "1", "R31", bands("brown", "black", "black", "black", "brown"), bands("brown", "black", "brown", "gold")),
    ("470 Ω", "4", "R16 R17 R26 R27", bands("yellow", "violet", "black", "black", "brown"), bands("yellow", "violet", "brown", "gold")),
    ("1 kΩ", "2", "R1 R2", bands("brown", "black", "black", "brown", "brown"), bands("brown", "black", "red", "gold")),
    ("4.7 kΩ", "1", "R10", bands("yellow", "violet", "black", "brown", "brown"), bands("yellow", "violet", "red", "gold")),
    ("10 kΩ", "8", "R6 R7 R11 R13 R15 R21 R23 R25", bands("brown", "black", "black", "red", "brown"), bands("brown", "black", "orange", "gold")),
    ("22 kΩ", "1", "R4", bands("red", "red", "black", "red", "brown"), bands("red", "red", "orange", "gold")),
    ("100 kΩ", "5", "R3 R12 R14 R22 R24", bands("brown", "black", "black", "orange", "brown"), bands("brown", "black", "yellow", "gold"))], "wide")}
<h3>Tell the capacitors apart</h3>{table(("Looks like", "Value", "Where", "Way round"), [
    ("Small disc marked <b>104</b>", "100 nF", "C3 C5 C31", "Either way"), ("Disc marked <b>103</b>, legs 2.5 mm apart", "10 nF", "C14 C24", "Either way"),
    ("Disc marked <b>103</b>, legs 5 mm apart", "10 nF", "C12 C22", "Either way"), ("Small can marked <b>4.7 µF</b>", "4.7 µF", "C1 C6 C11 C13 C21 C23", "Long leg in the <b>+</b> hole"),
    ("Can marked <b>47 µF</b>", "47 µF", "C2 C4 C8", "Long leg in the <b>+</b> hole")])}""", "Getting ready")

part("board", "Order the board, and check it on paper", f"""{do(
    f'Download <a href="{REPO}/raw/main/pcb/trng-gerbers.zip">trng-gerbers.zip</a> and upload it to a board factory such as JLCPCB or PCBWay. Choose <b>2 layers, 100 × 100 mm, 1.6 mm thick</b>. Leave everything else as it is.',
    'Check that the preview says <b>v1.3</b> and shows four buttons along the front.',
    'While you wait, print <a href="trng-paper-print.pdf">the full-size paper print</a> at <b>100%</b> ("Actual size"). The line at the top must measure 100 mm.',
    'Lay the screen, the battery and the bigger parts on the print. Their legs should match the holes.')}
{photo("bare", "The empty circuit board from above, with every part's name printed on it", "The empty board. Every part's name and value is printed at its place.")}""")

part("print", "Print the case", f"""<p>It's styled like a 1980s home computer. There are 12 parts, four of them tiny stripes, and no supports. The files are in <a href="{REPO}/tree/main/cad/out">cad/out</a>, already turned the right way up for printing.</p>
{table(("File", "Colour used here", "Notes"), [
    ("fit-test.stl", "any", "<b>Print this first.</b> The corner of the lid with the ROLL hole and one screw post"), ("case-lid.stl", "beige", "Prints face down, so the top comes out smooth"), ("panel.stl", "black", "The frame around the screen. Face down"), ("stripe.stl", "red, orange, yellow, teal", "<b>Print one of each colour</b>, or print four and paint them"),
    ("case-base.stl", "black", "Flat side down"), ("key-roll.stl", "red", "Face down"), ("key-dice.stl, key-many.stl, key-adv.stl", "dark brown", "All three are the same shape. Face down"), ("slider.stl", "black", "Sits on the ON/OFF switch")])}
<p>Settings that suit it: 0.2 mm layers, 3 walls, 15% infill, PLA or PLA+. Use a brim if corners lift.</p>
{do('Print <b>fit-test</b> and <b>key-roll</b>. The key should drop through the hole and slide freely. If it sticks, sand the key a little, or set "horizontal expansion" to about −0.1 mm in your slicer.',
    "Try a heat-set insert in the test corner: iron at about 220 °C, push slowly, and stop when it's level.", "Happy? Print the rest.", "Press the <b>four inserts</b> into the posts inside the lid, straight and level with the end.",
    "If you want the letters to stand out, rub a little acrylic paint into them and wipe the surface clean. It helps most on the underside: white paint makes the quick guide easy to read on black plastic.",
    "Paint the name on the <b>panel</b> the same way, in cream or white. Do it before gluing.",
    "Glue the <b>panel</b> into its shallow pocket in the lid, with a few tiny dots of super glue. Then glue the <b>four stripes</b> into the slot beside the name: red at the top, then orange, yellow and teal.")}
{photo("case-front", "The finished case, like a 1980s computer: a beige lid, a black panel with coloured stripes round a blue screen, three brown keys and a red ROLL key", "The finished case, with the name painted. The holes at the back are for the light, and for reaching the three trimmers with a screwdriver.")}""")

part("software", "Put the software on the XIAO", f"""<p>Do this before soldering. The board's 5 V stays off until the software turns it on, so the later checks need it.</p>
{do("Plug the XIAO into a computer with the USB-C data cable. Press its tiny reset button <b>twice, quickly</b>. A new drive appears.",
    'Download CircuitPython from <a href="https://circuitpython.org/board/Seeed_XIAO_nRF52840_Sense/">circuitpython.org</a> (the same file suits the plain XIAO nRF52840). Copy the <b>.uf2</b> file onto the drive. The drive vanishes, then comes back as <b>CIRCUITPY</b>.',
    f'Download <a href="{REPO}/raw/main/software/code.py">code.py</a> and copy it onto CIRCUITPY, replacing the one that\'s there. Copy <a href="{REPO}/raw/main/software/words.txt">words.txt</a> and <a href="{REPO}/raw/main/software/names.txt">names.txt</a> there too. They\'re the lists it picks words and names from.', f'Copy <a href="{REPO}/raw/main/software/settings.toml" download>settings.toml</a> there as well, replacing the one that\'s there. It turns Bluetooth off, so nobody can pair with the board. Unplug it and plug it in again to make it count.', "That's all. It starts by itself whenever it has power. Unplug it.")}
<h3>Want different dice?</h3><p>Open <code>code.py</code> on the CIRCUITPY drive in any text editor and change the <code>DICE</code> list near the top. For example, add <code>("D3", 3)</code>, or <code>("1 to 37", 37)</code> for a plain range. The second number is how many different results there are, so for −5 to 5 it's <code>("-5 to 5", 11)</code>, because 0 counts too. For dates, <code>YEARS</code> sets the first and last year, and <code>CLOCK</code> can be 12 or 24. Save, and it restarts with your list.</p>
<h3>Put your own names in the hat</h3><p>Open <code>names.txt</code> and replace <code>player 1</code> to <code>player 8</code> with your own names, one on each line, up to 16 plain letters. NAME then draws them without repeats. Chores or dinners work too.</p>
<h3>Want different words?</h3><p>Edit <code>words.txt</code>, with one word or short phrase on each line, up to 16 plain letters and spaces. It comes with 2,938 everyday words, chosen for drawing and guessing games. Codes use the characters in <code>CHARS</code>, in <code>code.py</code>. <code>LOTTO</code> is there too: change <code>6, 49</code> to suit your lottery.</p>""")

part("solder", "Soldering, in one minute", f"""{do("Push the part's legs through from the <b>top</b> (the printed side), then bend them out a little so it stays put.", "Turn the board over. Touch the iron to the <b>leg and the metal ring together</b> for about two seconds.",
    "Feed in a little solder until it flows round the leg and makes a small shiny cone. Take the solder away, then the iron.", "Cut the leg just above the cone. Hold the end so it can't fly.")}
<ul><li><b>Good:</b> a shiny cone that touches the ring all round.</li><li><b>A ball sitting on top:</b> the ring wasn't hot enough. Heat it again.</li><li><b>Solder touching the next leg:</b> heat it, and drag the iron away between the two.</li></ul>
{note("Cut them short", "Keep every leg under 3 mm on the underside. In the case there are 5 mm of room below the board.")}""", "Building the board")

part("low", "Step 1: the flat parts", f"""<p>Lowest parts first, so the board lies flat while you work.</p>
<h3>Resistors</h3><p>They can go either way round. Bend the legs down close to the body.</p>
{place(R(1, 2, 5, 6, 7, 3, 4, 27, 17, 10, 31), "The resistors on the left. R10 is above the XIAO, and R31 is near the left edge.", (0, 0, 60, 60), names={
    "R1": "R1 1k", "R2": "R2 1k", "R5": "R5 47", "R6": "R6 10k", "R7": "R7 10k", "R3": "R3 100k", "R4": "R4 22k", "R27": "R27 470", "R17": "R17 470", "R10": "R10 4.7k", "R31": "R31 100"})}
{place(R(26, 25, 24, 23, 21, 22, 13, 14, 15, 16, 12, 11), "The resistors round the op-amp. The bottom half is a mirror image of the top half.", (52, 0, 100, 48), {
    "R26": "R26 470", "R25": "R25 10k", "R24": "R24 100k", "R23": "R23 10k", "R21": "R21 10k", "R22": "R22 100k", "R13": "R13 10k", "R14": "R14 100k", "R15": "R15 10k", "R16": "R16 470", "R12": "R12 100k", "R11": "R11 10k"})}
{do("Fit <b>R1 and R2</b> (1k), <b>R4</b> (22k), <b>R5</b> (47), <b>R10</b> (4.7k) and <b>R31</b> (100).", "Fit <b>R3, R12, R14, R22, R24</b> (100k).", "Fit <b>R6, R7, R11, R13, R15, R21, R23, R25</b> (10k).", "Fit <b>R16, R17, R26, R27</b> (470).", "Solder them all, cut the legs, and check that no place is empty.")}
<h3>Diodes</h3><p>These <b>must</b> go the right way round: the <b>stripe</b> goes at the end marked <b>K</b>.</p>
{place(["D2", "D3", "D4"], "All three are 1N5817. The stripe goes on the left.")}{do("Fit <b>D2, D3 and D4</b>, stripe at K. Solder.")}
<h3>Under the screen</h3><p>U4 and C31 end up underneath the screen, so they go in now, with no socket.</p>
{place(["U4", "C31"], "U4's notch points to the back of the board, towards R31.", (0, 45, 50, 95), {"U4": "U4 74AHCT595", "C31": "C31 104"})}
{do("Fit <b>U4</b>, notch towards the <b>back</b>. Solder two opposite corners, check it's flat, then do the rest.", "Fit <b>C31</b> (marked 104).", "Look closely at U4's 16 joints for solder touching between legs. It's hard to reach later.")}""")

part("mid", "Step 2: sockets and small parts", f"""{place(["U2", "U1", "DS1"], "Three sockets: the op-amp's, the XIAO's two rows, and the screen's row of 16.", names={"U2": "U2 socket", "U1": "XIAO sockets", "DS1": "Screen socket"})}
{do("Solder the <b>8-pin socket</b> at U2, its notch on the <b>left</b> to match the drawing. Leave the chip itself out.", "Solder the two <b>7-pin sockets</b> at U1. Tip: put a strip of pins or the XIAO itself in them first, so they stay in line.",
    "Solder the <b>16-pin socket</b> at SCREEN 1602. Solder one end pin, check that it stands straight, then do the rest.")}
{place(["C3", "C5", "C14", "C24", "C12", "C22"], "The disc capacitors. C12 and C22 are the ones with wide legs.", (35, 0, 100, 50), {"C3": "C3 104", "C5": "C5 104", "C14": "C14 103", "C24": "C24 103", "C12": "C12 103 wide", "C22": "C22 103 wide"})}
{do("Fit <b>C3 and C5</b> (marked 104).", "Fit <b>C14 and C24</b> (103, narrow legs) and <b>C12 and C22</b> (103, wide legs).")}
{place(["D1", "Q1", "Q2", "F1", "J2", "SW3"], "The light, the two noise transistors, the fuse, the battery socket and the ON/OFF switch.", names={"D1": "D1 light", "J2": "J2 battery"})}
{do("<b>D1</b>, the green light: <b>short leg in the square hole</b>.", "<b>Q1 and Q2</b>: match the flat side to the printed shape, and gently spread the legs. The leg marked C isn't used: that's on purpose. If you'd like to try different transistors, fit 3-pin sockets there instead.",
    "<b>F1</b>, the fuse, and <b>SW3</b>, the switch: either way round.", "<b>J2</b>, the battery socket: match its shape to the drawing.")}""")

part("tall", "Step 3: the tall parts", f"""{place(["SW1", "SW2", "SW4", "SW5"], "The four buttons. On the case, DICE is called WHAT and ADV/DIS is called MODIFY.", (0, 60, 100, 100), {"SW1": "SW1 ROLL", "SW2": "SW2 DICE", "SW4": "SW4 HOW MANY", "SW5": "SW5 ADV/DIS"})}
{do("Press the four buttons in until they sit flat, then solder them. The big one is ROLL. <b>If you're using the printed case, leave the coloured cap off</b>: the case has its own ROLL key.")}
{place(["RV1", "RV2", "RV3"], "The trimmers, marked 502. The brass screw goes at the right-hand end.", names={"RV1": "RV1 noise A", "RV2": "RV2 noise B", "RV3": "RV3 contrast"})}
{do("Fit the three trimmers, <b>screw to the right</b>. The legs aren't in the middle of the body, so match the printed shape.")}
{place(["C1", "C6", "C11", "C13", "C21", "C23", "C2", "C4", "C8"], "The can-shaped capacitors.", names={
    "C2": "C2 47", "C4": "C4 47", "C8": "C8 47", "C1": "C1 4.7", "C6": "C6 4.7", "C11": "C11 4.7", "C13": "C13 4.7", "C21": "C21 4.7", "C23": "C23 4.7"})}
{do("Fit <b>C1, C6, C11, C13, C21, C23</b> (4.7 µF), <b>long leg in the + hole</b>.", "Fit <b>C2, C4, C8</b> (47 µF), <b>long leg in the + hole</b>. The stripe on the can marks the minus side.")}
{place(["PS1", "U3"], "The 12 V converter and the 5 V step-up module.", (0, 0, 60, 45), {"PS1": "PS1 converter", "U3": "U3 step-up"})}
{do("<b>PS1</b>: the dot (pin 1) goes in the <b>square hole</b>, and the printed side faces U3. The label on the board says NME0512SC, even if yours is a RECOM.",
    "<b>U3</b>: solder its pins to the module first. The names on the module must match <b>SHDN, VIN, GND, VOUT</b> on the board. If they come out backwards, turn the module over.")}""")

part("xiao", "Step 4: the XIAO and its battery wires", f"""<p>The fiddliest bit of the build. The XIAO charges the battery through two small pads on its underside.</p>
{place(["U1"], "The two holes marked − and + sit under the XIAO. Its USB socket is at the left edge.", (0, 8, 45, 45), {"U1": "XIAO"})}
{do("Solder the XIAO's two rows of pins to it, long ends down.", "Turn it over. Solder about 4 cm of thin <b>red</b> wire to the pad marked <b>BAT+</b>, and <b>black</b> to <b>BAT−</b>. Touch each pad only briefly, and make sure the two don't touch each other.",
    "Pass the wires down through the holes under the XIAO: <b>red in +</b>, <b>black in −</b>. Plug the XIAO in with its USB socket at the board's edge.", "Leave enough slack to lift the XIAO out again, then solder the wires from underneath and trim them.")}""")

part("checks", "Step 5: check it with the meter", f"""<p><b>Nothing else goes in yet:</b> no op-amp chip, no screen, no battery. Hold the meter's black lead on the pad marked <b>GND</b>.</p>
{place(["TP4", "TP1", "TP2", "TP3"], "The four test pads.", names={"TP4": "GND", "TP1": "12V", "TP2": "OUT A", "TP3": "OUT B"})}
<h3>With no power</h3>{do("Set the meter to beep. Touch the red lead to <b>5V</b> (XIAO), <b>3V3</b> (XIAO), <b>12V</b>, <b>VOUT</b> (U3) and the <b>middle pin of the ON/OFF switch</b>, one at a time. <b>None may beep steadily.</b> A short chirp is fine. If one beeps, look for solder joining two pads.")}
<h3>With USB plugged in</h3><p>Set the meter to volts (DC, 20 V). Plug the XIAO into a phone charger or computer. If anything gets hot or smells, pull the plug.</p>
{table(("Red lead on", "Should read", "If it doesn't"), [
    ("U3, VIN", "4.5 to 5 V", "D2 backwards, or no USB power"), ("U3, VOUT", "about 5 V", "The software isn't on the XIAO, or U3 is the wrong way round"), ("12V pad", "11 to 14 V, green light on", "PS1 the wrong way round, or a short"),
    ("Op-amp socket, pin 8 (above pin 1)", "about 3.3 V", "R5, or the XIAO isn't pushed in"), ("XIAO pin A2", "2 to 2.5 V", "R3 or R4 has the wrong value"),
    ("Leg E of Q1, then Q2", "7 to 10 V, and at least 1 V under the 12V pad", "Sitting at 12 V? That transistor isn't making noise: try another"), ("Screen socket: 5V to GND", "about 5 V, <b>not minus</b>", "Don't fit the screen until this is right")])}""")

part("screen", "Step 6: the op-amp and the screen", f"""{do("Unplug the USB.", "Push the <b>MCP6022</b> chip into its socket, <b>notch to the left</b>. Check that all eight legs went in.", "Solder the <b>16-pin header</b> to the back of the screen, long pins pointing away from the glass.",
    "Fix the two <b>11 mm posts</b> to the board, in the two holes under the screen's front corners.", "Plug the screen in, leaving the battery out for now. All 16 pins must be in their holes: don't be one off.", "Plug in the USB. The screen lights up.",
    "Blank, or solid blocks? Turn <b>RV3 (CONTRAST)</b> until the letters are clear. It can take many turns.", "Check <b>OUT A</b> and <b>OUT B</b> with the meter: about 1.6 V each.")}
{photo("board-front", "The finished board with the screen showing D20 ADV 17", "The finished board. The battery lies flat under the screen.")}""")

part("trim", "Step 7: set the two noise trimmers", f"""<p>Every transistor is a little different, so you tell the board how much to amplify each one. You only do this once.</p>
{do("Unplug the USB. Hold <b>WHAT</b> (printed DICE on the board) down, plug the USB back in, and keep holding until two lines appear, starting with A and B.", "Turn <b>RV1</b> until line A says <b>GOOD</b>, at about 0.3 V. Anticlockwise should be more. If not, go the other way.",
    "Do the same with <b>RV2</b> for line B. The screws turn up to 25 times, so keep going.", "Press <b>ROLL</b> to finish.", "If a line stays on TURN UP all the way, unplug and fit another 2N3904 there: Q1 for A, Q2 for B.")}{attempt("setup", "Practise this on the simulation")}""")

part("battery", "Step 8: the battery", f"""{note("Check the plug first", "Battery makers don't agree on which wire is plus. A backwards battery can ruin the board or start a fire. The fuse and D4 are there to help, but don't rely on them.", "warn")}
{do("Hold the battery's plug as if you were about to push it into J2. Note which wire would meet the board's <b>+</b>.",
    "Set the meter to volts. Red lead on that wire's contact, black on the other. You want <b>about +3.7 V</b>. <b>If it shows a minus, stop:</b> swap the two contacts in the plug, one at a time, so they never touch each other.",
    "Unplug the USB and set the switch to <b>OFF</b>. Take the screen off.", "Stick the battery down flat inside its box with thin foam tape, its wires towards the right. Nothing sharp may touch it.",
    "Put the screen back on and fasten it to its posts with short M2.5 screws. <b>The screen must not press on the battery.</b>", "Plug the battery into J2, then switch <b>ON</b>. The screen comes up.")}
<h3>Charging</h3><p>Set the switch to <b>ON</b>, then plug in USB. With the switch OFF it doesn't charge. An 800 mAh battery needs roughly 10 hours to fill and gives very roughly 5 hours of use. Both are worked out, not measured.</p>""")

part("case", "Step 9: close the case", f"""{photo("case-open", "The board sitting in the black base", "The board sits in the base on its four corner posts.")}
{do("Switch the board <b>OFF</b> with a fingertip, so the slider lines up later.", "Lay the lid <b>face down</b> across two books, so the keys can hang through.",
    "Drop the <b>three brown keys</b> and the <b>ROLL key</b> into their holes from the inside, faces down. Their collars stop them falling through. ROLL's leg is slightly off-centre: it goes on the side nearest the outer wall.",
    "Drop the <b>slider</b> into its slot, pushed towards <b>OFF</b>.", "Turn the board over and lower it onto the lid, with the <b>USB socket at the USB opening</b>. The buttons go into the keys, and the switch's knob goes into the slider.",
    "Put the <b>base</b> on top. Its rim slips inside the lid.", "Fit the four <b>M3 × 10</b> screws from underneath. Snug, not tight.", "Turn it over. Every key should click, and the slider should click both ways. Add four stick-on feet in the corners, beside the screws, so they don't cover the writing.")}
{note("If a key doesn't click, or stays pressed", "The keys are cut to the switches' listed heights: 9.5 mm for the small ones and 7.3 mm for ROLL. If yours differ, change <code>up</code> in <code>key()</code> in <code>cad/case.py</code>, or sand the end of the key's leg.")}
{photo("case-usb", "The closed case, turned to show its left side", "The closed case. The USB-C opening is on its left side.")}
{photo("case-under", "The underside of the case, with a quick guide to the buttons, charging and setting the noise", "The underside has a quick guide. It's shown much lighter than the real black plastic, so you can read it.")}""")

part("use", "Using it", f"""{table(("Button", "What it does"), [
    ("<b>ROLL</b>", "Rolls"), ("<b>WHAT</b>", "Steps through D4, D6, D8, D10, D12, D20, D100, a coin, plain numbers (1 to 10, 100, 1000 and 1,000,000), ranges with minus numbers (−10 to 10, −100 to 100 and −999 to 999), a 16-digit number, then a date, a time, both together, a weekday and a month, then a word, a code and a letter, then a card, a name, an 8 ball answer and lottery numbers. <b>Hold it</b> to jump to the next group"),
    ("<b>HOW MANY</b>", "1 to 20 at once. <b>Hold it</b> to go back to 1. Dice show each one and the total. For a code, it sets the length. For the lottery, it's the number of tickets. Everything else is just listed"), ("<b>MODIFY</b>", "Changes how the choice works.<br><b>Dice and coins:</b> normal, advantage, disadvantage. It rolls everything twice, keeps the better (or worse) total, and shows both.<br><b>Numbers, dates, words and letters:</b> turns no repeats on or off.<br><b>Cards and names:</b> one deck that runs down, or a new deck every time.<br><b>Codes:</b> capitals, small letters, both, or both with symbols.<br><b>16 DIGITS:</b> plus numbers only, or plus and minus. The minus sign needs a space, so those have 15 digits")])}
{note("Two buttons have other names on the circuit board", "<b>WHAT</b> is printed DICE, and <b>MODIFY</b> is printed ADV/DIS. The board was made before they learned their other jobs. The case has the new names.")}
<h3>Drawing without repeats</h3><p>Cards and names never repeat until all of them have come out. Then the next roll starts again with everything back in. The top line shows how many are left when there's room. Near the end, you may get fewer than you asked for.</p><p>Changing HOW MANY doesn't touch the deck. While you wait to roll, the bottom line shows what's left, such as 47 LEFT. Press <b>MODIFY</b> and it says NEW DECK: now every deal starts from a full deck. Press it again to go back to one deck, freshly shuffled.</p><p>To do the same with numbers, pick <b>1 to 100</b> and press <b>MODIFY</b> once. It says NO REPEATS. Press it again to allow repeats.</p>
<p>The board remembers what's out while it sleeps, but forgets when you switch it off. In a list, cards are shortened: QH is the queen of hearts, and 10S is the ten of spades.</p>
<h3>Good to know</h3><ul><li>A long list turns its pages by itself. With several dates, each gets its own page.</li><li>Dates run from 2000 to 2099 unless you change that. The board has no clock, so it doesn't know today's date.</li><li>Lottery numbers from this board are no luckier than any others.</li><li>After a minute it sleeps. Any button wakes it, and ROLL wakes it and rolls.</li><li>The little battery at the top right shows the charge.</li><li>Finished for the day? Slide the switch to OFF.</li></ul>
{note("Not for passwords", "It hasn't been tested to a security standard. Use it for games, raffles and deciding who does the dishes. That goes for the random codes too.")}""", "Using it")

part("trouble", "If something doesn't work", f"""<p>Before every roll, the board listens to both noise sources and checks them. If something's wrong, it says so and gives <b>no number</b>.</p>
{table(("Screen says", "What to do"), [
    ("A TOO QUIET, B TOO QUIET", "Turn that trimmer up. Still quiet? Try another transistor (A = Q1, B = Q2)"), ("A TOO LOUD, B TOO LOUD", "Turn that trimmer down"), ("A IS HUMMING, B IS HUMMING", "It's picking up mains hum. Move it away from chargers and lamps"),
    ("A IS STUCK, B IS STUCK", "Check the soldering in that half, or try another transistor"), ("A COPIES B", "Both are picking up the same interference. Try another charger, or run on battery"), ("12V IS …", "The converter isn't giving 12 V. Charge the battery, then check PS1"),
    ("LOW BATTERY", "It still works. Charge it soon"), ("Nothing at all", "Press a button, in case it's asleep. Green light off: flat battery, switch off, or no software. Green light on: turn RV3")])}
<div class="web"><p>See each fault on the simulation:</p><p class="btns"><button type="button" class="plain" data-try="q1">Dead transistor</button><button type="button" class="plain" data-try="hum">Mains hum</button><button type="button" class="plain" data-try="copy">A copies B</button><button type="button" class="plain" data-try="v12">No 12 V</button><button type="button" class="plain" data-try="low">Low battery</button></p></div>""")

part("how", "The circuit", f"""<p>For the way the numbers are made, see <a href="#random">How the random numbers work</a>. To see the signals move, see <a href="#watch">Follow a roll</a>. This part is for people who want the part names.</p>
<ul><li><b>Noise:</b> Q1 and Q2, fed from 12 V through R11, R12, R21 and R22.</li><li><b>Amplifier:</b> U2, one half for each hiss. RV1 and RV2 set how much.</li><li><b>Measuring and maths:</b> the XIAO, on its pins A0 and A1. It checks the 12 V on A2.</li><li><b>Screen:</b> three wires go from the XIAO to U4, and six from U4 to the screen.</li></ul>
<h3>The power</h3><p>U3 turns the battery's 3.7 V into 5 V, and PS1 turns that into 12 V. The software switches U3 off when the board sleeps, which turns off the noise, the screen and the green light together.</p>
<p>The full circuit: <a href="trng-schematic.pdf">schematic (PDF)</a>. Everything needed to change it is <a href="{REPO}">on GitHub</a>.</p>""", "More")
