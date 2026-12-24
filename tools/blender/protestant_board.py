"""The board of the Ten Commandments in the Protestant church (research/periods/protestant.md F20): one square image,
two painted tablets with gilt lettering. The words are the commandments of Exodus 20 in the Dutch States Bible (first
printed 1637, public domain), each cut to its first clause, in the spelling of a later edition. Pure Python; painted by
tools/murals_protestant.py."""
import wallpaint

SIZE = (1024, 1024)
ATLAS = wallpaint.Atlas("text_board", "assets/murals/protestant_board.webp", SIZE, 0, {"board": (0, 0, 1024, 1024)}, {})
HEADING = "Exodus 20"
TABLETS = (
    (("I", "Gij zult geen andere goden voor Mijn aangezicht hebben."),
     ("II", "Gij zult u geen gesneden beeld, noch enige gelijkenis maken."),
     ("III", "Gij zult den naam des HEEREN uws Gods niet ijdellijk gebruiken."),
     ("IV", "Gedenkt den sabbatdag, dat gij dien heiligt.")),
    (("V", "Eert uw vader en uw moeder."),
     ("VI", "Gij zult niet doodslaan."),
     ("VII", "Gij zult niet echtbreken."),
     ("VIII", "Gij zult niet stelen."),
     ("IX", "Gij zult geen valse getuigenis spreken tegen uw naaste."),
     ("X", "Gij zult niet begeren uws naasten huis.")),
)
