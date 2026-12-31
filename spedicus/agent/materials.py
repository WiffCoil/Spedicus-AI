"""What things are made of, as an artist sees them: their colors, their marks, their edges, their light. artist.py turns words into art styles with it.

A line of TABLE: the words | the colors that such a thing really has | what it does to a design (the fields of artist.DEFAULT; night or day says how light the ground is, font which lettering
suits). A star at the end of a word stands for any ending. The names of the colors are those of COLORS.
"""
import re

COLORS = {k: v for k, v in (pair.split("=") for pair in """black=#17151a ink=#1c1f2e soot=#26221f charcoal=#33323a coal=#211f22 slate=#4b5661 graphite=#4d4f55 lead=#5c6068 iron=#54504e steel=#7d8a96 silver=#b9c1c8 grey=#8b8d92 gray=#8b8d92 ash=#a7a49e
 white=#f8f6f0 snow=#f3f7fa ivory=#f3ead3 cream=#f6e8c8 bone=#e6dcc4 pearl=#e9e4e1 milk=#f5f1e6 chalk=#eeebdf eggshell=#efe6d2 vanilla=#f5e4b0
 red=#c8362e scarlet=#d8301f crimson=#a51c30 ruby=#9c1435 cherry=#b3202f brick=#a34a35 rust=#a5491f maroon=#5e1a26 wine=#5b1a2f burgundy=#651c32 vermilion=#dd4527 terracotta=#c2623f clay=#b06b4a coral=#ee7a62 salmon=#ef9a82 tomato=#dc4a34
 pink=#e98fae rose=#d9677f blush=#efc3bd magenta=#c4267c fuchsia=#d1308f raspberry=#b02554 peach=#f3b68d apricot=#f0a662
 orange=#e87f2a tangerine=#ee7a1f amber=#dd9422 copper=#b0683a bronze=#8a6236 brass=#b9923f gold=#d8a93a golden=#d8a93a honey=#d99a2b mustard=#c99a2c ochre=#bd8431 saffron=#e8a020 yellow=#efc62f lemon=#f2dd4e straw=#dcc37a butter=#f2dc8c wheat=#dcbf84
 brown=#76492c chestnut=#6d3a26 chocolate=#4b2b20 coffee=#4a3224 walnut=#5a3d2b caramel=#b3763b tan=#c79f6d beige=#dccbaa sand=#d9c08f khaki=#a99b6b sepia=#6b4a30 umber=#5a4330 parchment=#ead9b0 kraft=#c49a6c cork=#bd8f5e oak=#a97c4d pine=#c79a62
 green=#3f8f4f olive=#6f7234 moss=#667a35 sage=#9aa988 fern=#4f8142 forest=#23492f emerald=#13835b jade=#4ba381 mint=#a9dcc0 lime=#a5cb3b pistachio=#b9cd8a seaweed=#3c5a3c bottle=#17442f verdigris=#5fa596
 teal=#1e7f83 turquoise=#38b0ad aqua=#74cfcf cyan=#2fb7d6 petrol=#14505c blue=#2f64b0 navy=#1a2747 cobalt=#1f4aa8 indigo=#2c2a68 ultramarine=#2a35a0 sky=#92c7e8 denim=#456a94 ice=#cfe6ef powder=#b8d2e2 cornflower=#6c93d8 sapphire=#173f86 midnight=#131a36
 purple=#6b3a88 violet=#7347a8 lavender=#b7a4d6 lilac=#c9acd6 plum=#5a2750 mauve=#a57a98 aubergine=#3a1c36 grape=#4f2a68""".split())}
TINTS = {"dark": -.16, "deep": -.12, "dim": -.1, "dusky": -.08, "night": -.2, "light": .14, "pale": .18, "faded": .1, "soft": .08, "bright": .05, "washed": .12, "dusty": .05, "dirty": -.05, "old": .03}  # Lighter or darker.
DULL = {"pale": .6, "faded": .5, "dusty": .5, "dirty": .5, "washed": .55, "soft": .8, "old": .7, "bright": 1.35, "vivid": 1.45, "neon": 1.5, "glowing": 1.3, "deep": 1.15}  # More or less color.

TABLE = """
velvet velour | aubergine wine crimson rose | surface=linen mark=strokes size=.3 light=soft depth=.8 line=none hold_to=.8 night change=curtain form=round
silk satin | ivory rose jade gold | surface=linen mark=wash size=.6 light=soft depth=.7 line=gold weight=.2 form=wavy bend=.3 motion=swing change=curtain
quilt* patchwork patch* | navy brick mustard cream teal | surface=linen mark=tiles size=.7 turn=.2 line=seam border=stitched light=relief depth=.4 hold_to=.75 font=stitch
cloth fabric textile* linen cotton | beige denim brick cream | surface=linen mark=threads size=.35 line=seam border=stitched light=soft
wool* yarn knit* sweater* mitten* scarf | cream crimson forest mustard | surface=linen mark=threads size=.6 turn=.15 line=none light=relief depth=.5 form=round bend=.3 motion=threes font=felt
thread* sew* sewn stitch* embroider* needle* seam* | cream crimson navy gold | mark=threads size=.4 line=seam border=stitched font=stitch
lace doily | ivory pearl mauve plum | surface=linen mark=rings size=.35 turn=.05 line=double weight=.2 border=deckle line_color=ivory
carpet rug* tapestry kilim | maroon navy ochre cream forest | surface=linen mark=threads size=.5 turn=.05 line=seam border=thick light=flat hold_to=.9 form=angular
denim jeans | navy denim powder caramel | surface=linen mark=threads size=.25 line=seam border=stitched line_color=caramel wear=.4
basket* wicker weav* woven straw | umber oak straw cream | surface=linen mark=threads size=.8 turn=.1 light=relief depth=.6 line=ink hold_to=.8
leather saddle* boot* | chocolate chestnut caramel sand | surface=plain mark=wash size=.4 line=seam border=stitched light=relief wear=.5 ground=chestnut font=shadow
coat* jacket* | ink walnut denim ash | surface=linen mark=scraps line=seam wear=.3
paper papers envelope* letter* postal | ink kraft cream brick | surface=paper mark=scraps line=cut light=soft depth=.4 change=page
ticket* stub* coupon* | ink vermilion teal straw cream | surface=paper mark=flat size=.35 line=ink weight=.35 border=deckle wear=.6 change=tear hold_to=.9 light=flat form=wide bend=.1 font=noir ground=cream
stamp* postage | navy crimson sage cream | surface=paper mark=hatch size=.2 line=ink weight=.3 border=deckle hold_to=.9 wear=.35 light=flat font=line
newspaper* newsprint gazette headline* | black graphite ash bone | surface=paper mark=dots size=.4 line=ink wear=.5 change=page hold_to=.95 light=flat font=noir ground=bone
map* atlas chart* | umber sage ochre sky parchment | surface=parchment mark=hatch size=.3 line=ink weight=.25 wear=.4 light=flat hold_to=.7 font=blueprint border=thin
cardboard carton box boxes | walnut kraft tan cream | surface=paper mark=scraps size=.6 line=cut light=relief depth=.5 form=angular bend=.3 ground=kraft motion=stopmotion hold_to=.6
wallpaper | sage mustard rose cream forest | surface=paper mark=tiles size=.6 turn=.05 line=ink border=vine wear=.35
torn tear* ripped ragged | change=tear border=deckle wear=.6 line=cut
collage scrap* snippet* | ink brick mustard teal cream | surface=paper mark=scraps size=.6 turn=.7 line=cut border=deckle change=tear light=soft depth=.5 wear=.4 motion=stopmotion
book* page* novel library | sepia maroon forest parchment | surface=parchment mark=hatch size=.25 line=ink weight=.3 change=page border=thin wear=.4
origami fold* pleat* | ink vermilion ice cream | surface=paper mark=flat light=steps depth=.7 form=angular bend=.7 line=none change=page
ink* quill* calligraph* brush* | black ink ash ivory | surface=paper mark=strokes size=.5 turn=.4 line=ink weight=.7 light=flat change=drip hold_to=.9 font=woodblock
pencil* sketch* graphite | graphite ash cream | surface=paper mark=hatch size=.2 turn=.4 line=chalk weight=.3 light=flat motion=twos hold_to=.7 font=blueprint
chalk* pastel* | charcoal rose sky butter chalk | surface=board mark=strokes size=.4 turn=.5 line=chalk weight=.6 light=flat night font=chalkboard change=wipe
crayon* wax candle* | umber crimson amber honey cream | surface=paper mark=strokes size=.6 turn=.6 line=chalk weight=.6 light=glow depth=.5 motion=twos font=crayon
paint* fresco mural* gouache | umber terracotta verdigris ochre cream | surface=canvas mark=strokes size=.5 turn=.45 line=none light=soft depth=.5 wear=.3
watercolo* wash* puddle* rain rainy drizzle | slate petrol powder ice | surface=paper mark=wash size=.7 turn=.5 line=none light=soft depth=.3 change=drip border=none form=wavy bend=.2
storm* thunder* | ink slate steel lemon | surface=canvas mark=strokes size=.6 turn=.8 light=steps depth=.8 line=chalk night motion=jitter
wood* plank* log cabin timber oak | walnut chestnut oak straw | surface=wood mark=hatch size=.4 turn=.15 line=cut weight=.5 light=relief depth=.5 ground=oak font=shadow
carv* whittl* woodcut linocut | black umber brick cream | surface=wood mark=hatch size=.5 turn=.2 line=cut weight=.7 light=steps depth=.6 hold_to=.9 font=woodblock
driftwood beach shore | slate verdigris sand bone | surface=wood mark=wash size=.5 line=none wear=.6 light=soft
bark tree* forest woods | walnut moss fern sage | surface=wood mark=strokes size=.5 turn=.4 line=ink border=vine light=soft
leaf leaves garden* fern* moss* ivy jungle | forest moss fern lime cream | surface=canvas mark=scales size=.5 turn=.5 line=ink border=vine form=wavy bend=.25 motion=swing light=soft
flower* petal* blossom* | forest rose blush butter cream | surface=paper mark=wash size=.5 line=ink weight=.2 border=vine form=round bend=.25 motion=swing
mushroom* fungus fungi | umber brick tan cream sage | surface=paper mark=dots size=.5 line=ink form=round bend=.4 light=soft border=vine
stone* rock* granite cave* cliff* | charcoal slate ash sand | surface=stone mark=spray size=.4 line=chalk weight=.5 light=relief depth=.6 ground=ash form=angular bend=.2 wear=.4
marble | slate ash pearl gold | surface=stone mark=wash size=.7 turn=.6 line=gold weight=.25 light=soft ground=pearl
mosaic* tile* tiled | navy teal terracotta gold ivory | surface=stone mark=tiles size=.4 turn=.15 line=double weight=.4 light=relief depth=.4 border=thick hold_to=.8 form=true font=glass
brick* wall* chimney* | umber brick terracotta sand | surface=stone mark=bricks size=.5 turn=.1 line=chalk weight=.5 light=flat ground=brick
sand* desert dune* | sepia terracotta sand butter | surface=canvas mark=spray size=.25 turn=.4 line=none light=soft depth=.5 ground=sand change=drip form=wavy bend=.15
clay pottery ceramic* pot pots kiln | umber clay terracotta cream | surface=stone mark=rings size=.6 turn=.1 line=cut light=relief depth=.6 form=round bend=.4 motion=stopmotion font=clay
porcelain china teacup* teapot* | navy cobalt cornflower snow | surface=plain mark=strokes size=.3 turn=.25 line=ink weight=.35 line_color=cobalt light=soft hold_to=1 border=vine ground=snow form=round bend=.2 font=line
glass glassy window* bottle* | petrol emerald aqua amber | surface=plain mark=tiles size=.7 turn=.7 line=double weight=.5 light=glow depth=.7 hold_to=.5 font=glass
mirror* | slate silver ice gold | surface=metal mark=tiles size=.8 turn=.6 line=gold light=glow border=arch
ice* icy frozen frost* glacier winter* snow* | navy steel sky ice snow | surface=plain mark=scales size=.35 turn=.5 line=chalk weight=.3 light=glow depth=.4 ground=ice form=angular bend=.25 line_color=snow
crystal* gem* jewel* diamond* | indigo sapphire ruby emerald pearl | surface=night mark=scales size=.6 turn=.4 line=glow light=glow depth=.8 form=angular bend=.5 night
gold* gilded gilt | sepia bronze gold butter | line=gold weight=.4 line_color=gold light=halo
silver* | charcoal steel silver snow | line=double line_color=silver light=relief
brass bronze copper | walnut copper brass verdigris | surface=metal mark=hatch size=.25 line=double light=relief depth=.7 ground=bronze wear=.3
metal* tin iron steel | charcoal iron steel silver | surface=metal mark=hatch size=.25 turn=.1 line=cut light=relief depth=.7 ground=steel form=angular bend=.2 motion=stopmotion
rust* scrapyard junk | soot rust terracotta verdigris | surface=metal mark=spray size=.5 turn=.6 line=ink wear=.85 light=relief ground=rust
clock* watch* gear* clockwork machine* | soot bronze brass cream | surface=metal mark=rings size=.4 turn=.05 line=double weight=.4 light=relief motion=threes change=iris hold_to=.8 font=rubber
circuit* computer* robot* wire* wires cable* | midnight forest lime gold | surface=board mark=threads size=.5 turn=.05 line=glow weight=.3 light=glow form=angular bend=.3 night font=xray change=wipe
neon lamp* lantern* lightbulb* bulb* | midnight plum magenta amber | surface=night mark=wash size=.4 line=glow weight=.4 light=halo depth=.8 night font=neon
city street* metro subway tram bus buses station* railway train* | charcoal petrol vermilion mustard bone | surface=plain mark=flat line=ink weight=.4 light=steps form=angular bend=.15 change=wipe font=poster
harbor harbour ship* sail* sailor* lighthouse* boat* port | navy petrol brick rope bone | surface=canvas mark=hatch size=.4 line=ink weight=.5 wear=.4 motion=swing light=soft font=shadow
sea ocean wave* underwater aquarium reef | navy petrol turquoise aqua coral | surface=canvas mark=wash size=.7 turn=.4 line=none light=glow depth=.4 form=wavy bend=.4 motion=swing change=drip
fish* scale* mermaid* | petrol teal silver coral | mark=scales size=.45 turn=.15 line=ink light=glow form=wavy bend=.2
night midnight evening dusk | midnight indigo violet butter | surface=night night light=halo depth=.6 change=fade line=glow weight=.2
star* starry space galaxy planet* moon* moonlit | midnight indigo lavender butter | surface=night night mark=spray size=.25 turn=.8 light=halo depth=.7 line=glow weight=.25 change=iris
dawn morning sunrise | mauve salmon apricot vanilla | light=glow depth=.6 mark=wash size=.7 line=none day change=fade
noon summer* sun* sunny | brick tangerine lemon cream sky | light=glow depth=.7 day hold_to=.4
sunset autumn fall harvest | maroon rust amber wheat | light=glow depth=.6 mark=strokes hold_to=.7
fog* foggy mist* misty smoke* smoky haze | charcoal slate ash pearl | mark=wash size=.8 turn=.4 line=none light=soft depth=.4 change=fade hold_to=.7
fire* flame* ember* lava volcano* | soot crimson tangerine lemon | surface=night night mark=strokes size=.5 turn=.7 light=glow depth=.9 line=glow line_color=tangerine form=wavy bend=.3 motion=jitter change=drip
shadow* silhouette* dark darkness | black charcoal umber amber | light=steps depth=.9 night hold_to=.9 line=none
ghost* haunted spooky eerie graveyard | ink petrol sage bone | surface=night night mark=spray light=halo depth=.6 line=chalk weight=.3 form=tall bend=.3 change=fade motion=swing
circus carnival fair clown* | navy crimson gold cream | surface=canvas mark=flat line=double weight=.6 light=halo border=arch change=curtain form=round bend=.2 font=rubber
theater theatre stage opera puppet* | maroon crimson gold cream | surface=wood mark=flat light=halo depth=.8 change=curtain border=arch form=paperdoll bend=.5 motion=swing line=cut font=rubber
cinema film projector movie* | soot sepia ash cream | surface=plain mark=spray size=.15 border=film light=halo wear=.5 change=iris motion=twos font=rubber
photograph* photo* album polaroid | sepia umber tan cream | surface=paper mark=dots size=.15 line=none border=deckle wear=.5 light=soft
poster* billboard* signboard* sign | navy vermilion mustard cream | surface=paper mark=flat line=none light=steps depth=.6 border=thick hold_to=.9 font=poster
print* screenprint risograph | cobalt coral lemon cream | surface=paper mark=dots size=.5 turn=.1 line=none light=steps hold_to=1 wear=.2 font=poster
comic* | black scarlet yellow snow | surface=paper mark=dots size=.5 line=ink weight=.8 light=steps depth=.7 change=wipe font=toon
toy* doll* marionette | brick teal mustard cream | surface=wood mark=flat light=relief depth=.6 form=round bend=.4 motion=stopmotion line=none font=paper
button* bead* sequin* confetti sprinkle* | navy magenta turquoise lemon snow | mark=dots size=.75 turn=.6 line=seam light=relief depth=.5 font=stitch
candy sweet* sugar lollipop* cake* icing bakery | raspberry pink mint vanilla snow | surface=plain mark=rings size=.6 line=none light=relief depth=.5 form=round bend=.5 day motion=swing change=drip font=balloon
chocolate coffee | coffee chocolate caramel cream | surface=plain mark=wash size=.5 light=soft ground=caramel line=ink
bread biscuit* gingerbread cookie* | walnut caramel wheat cream | surface=paper mark=spray size=.2 line=cut line_color=milk weight=.5 form=round bend=.4 light=relief
fruit* orange* lemon* berr* | forest raspberry tangerine lemon cream | mark=spray size=.3 light=steps form=round bend=.3 day
spice* market* bazaar | maroon saffron turmeric teal cream | surface=linen mark=tiles size=.35 line=double border=arch light=soft hold_to=.7 font=shadow
kite* balloon* sky cloud* wind windy | cobalt sky snow coral | mark=strokes size=.7 turn=.3 light=soft depth=.3 day motion=swing form=wavy bend=.2
feather* bird* wing* | petrol emerald ochre bone | mark=scales size=.5 turn=.3 line=ink weight=.2 light=soft motion=swing
butterfl* moth* insect* beetle* | ink emerald copper lilac | mark=scales size=.35 turn=.1 line=double weight=.3 light=glow
fur furry bear* fox* | chocolate rust tan cream | mark=strokes size=.3 turn=.35 line=none light=soft form=round bend=.25
bone* skeleton* fossil* | umber khaki bone | surface=stone mark=spray size=.3 line=chalk weight=.4 light=relief wear=.7 hold_to=.9
temple* church cathedral icon* | midnight crimson gold ivory | surface=wood mark=flat line=gold weight=.4 light=halo border=arch form=tall bend=.3 change=curtain font=glass
castle* knight* medieval tale* legend* myth* | sepia crimson forest gold parchment | surface=parchment mark=hatch line=ink border=vine change=page form=tall bend=.15 font=manuscript
scroll* papyrus egypt* | sepia terracotta teal ochre parchment | surface=parchment mark=flat line=ink border=thick form=paperdoll bend=.4 light=flat hold_to=.95 wear=.5 ground=parchment
attic dust* dusty antique vintage old ancient | umber sepia khaki cream | wear=.6 light=soft
worn faded weathered tattered shabby | umber ash cream | wear=.8 hold_to=.6 border=deckle
new clean shiny polished modern | wear=0 light=relief
broken cracked shattered | mark=tiles turn=.9 wear=.7 form=angular bend=.4
messy wild chaotic crazy nervous angry | turn=.9 motion=jitter
tidy neat orderly calm quiet peaceful still | turn=.1 motion=smooth light=soft
cozy cosy warm homely gentle tender | rust honey cream | light=glow depth=.5 form=round bend=.2
cold lonely sad gloomy melancholy | ink slate powder ash | light=soft depth=.4 form=tall bend=.2 hold_to=.8
happy cheerful playful silly funny joyful | coral lemon turquoise snow | form=round bend=.4 motion=swing day
strange dreamy dream* magic* magical enchanted secret* | indigo violet jade butter | light=halo form=wavy bend=.35 change=iris mark=wash
elegant fancy noble grand | aubergine gold ivory | line=gold weight=.25 border=arch turn=.1 form=tall bend=.15 font=glass
tiny fine delicate thin | size=.15 weight=.15
huge coarse rough thick bold heavy | size=.75 weight=.75
soft fluffy fuzzy | light=soft form=round line=none
sharp jagged spiky pointed edgy | form=angular bend=.6 line=cut
wobbly crooked curvy swirl* | form=wavy bend=.5 mark=rings
tall long slender | form=tall bend=.5
dot* dotted speckle* freckle* | mark=dots size=.5
stripe* striped line lines hatch* scratch* | mark=hatch size=.4 line=ink
grid square* checker* chess | mark=tiles size=.5 turn=0
ring* circle* ripple* spiral* | mark=rings size=.6 turn=.2
splash* splatter* spray* graffiti | charcoal magenta cyan lime snow | mark=spray size=.7 turn=.9 line=ink change=drip surface=stone font=toon
glow* shining shine luminous bright | light=glow depth=.8 line=glow
outline* contour* | line=ink weight=.6
flat simple plain | mark=flat light=flat surface=plain
night-market | midnight crimson amber jade | night light=halo
hospital laboratory lab | petrol mint ice snow | surface=plain mark=flat line=ink weight=.2 light=flat day turn=0
school classroom kid* child* | forest crimson lemon chalk | mark=strokes line=chalk weight=.6 form=round bend=.3 motion=twos font=crayon
kitchen recipe* | brick mint butter cream | surface=paper mark=tiles size=.5 line=ink weight=.3 day
farm barn field* meadow | umber brick fern wheat | surface=canvas mark=strokes line=ink light=soft day
mountain* valley peak* | ink petrol sage ice | mark=scraps size=.8 line=none light=steps form=angular bend=.3
raincoat* umbrella* | petrol lemon crimson ice | mark=wash line=cut light=soft
"""
COLORS.update(rope="#c9ae7c", turmeric="#dfa11f")


def _entries():
    for row in filter(None, map(str.strip, TABLE.splitlines())):
        heads, *rest = (part.strip() for part in row.split("|"))
        colors, does = (rest[0], rest[1]) if len(rest) == 2 else ("", rest[0])
        fields = {}
        for word in does.split():
            key, _, value = word.partition("=")
            fields[key] = True if not value else float(value) if re.fullmatch(r"[\d.]+", value) else value
        yield re.compile("(?:" + "|".join(re.escape(w.rstrip("*")) + (r"\w*" if w.endswith("*") else "(?:e?s)?") for w in heads.split()) + ")"), [COLORS[c] for c in colors.split()], fields


ENTRIES = [*_entries()]
KNOWS_NOT = set("a an the of from with and or in on at like made by to for some old very it its is are that this these style look art new".split()) - {"old"}


def hits(text):
    """What the table knows about a text: [(word, colors, fields)], in the order of the words. The last entry for a word that fits is not better than the first."""
    out = []
    for word in re.findall(r"[a-z]+(?:-[a-z]+)*", str(text).lower()):
        for part in dict.fromkeys((word, *word.split("-"))):
            if part not in KNOWS_NOT and (hit := next(((part, c, f) for sign, c, f in ENTRIES if sign.fullmatch(part)), None)):
                out.append(hit)
    return out


# What the dice put together when nobody has a wish. The further apart the better: what is made of what, by which craft, where, when, in which mood.
STUFF = ["velvet", "old tickets", "wool", "rusty tin", "porcelain", "torn wallpaper", "candle wax", "driftwood", "sea glass", "postage stamps", "gingerbread", "copper wire", "wicker", "leather", "ice", "moth wings", "brass gears", "denim", "sugar icing",
         "pencil dust", "river stones", "marble", "feathers", "playful buttons", "cardboard", "faded maps", "lace", "coffee", "silk", "mushroom caps", "fish scales", "crystal", "smoke", "bark", "newspaper"]
CRAFTS = ["sewn as a quilt", "carved like a woodcut", "laid as a mosaic", "woven like a basket", "folded with sharp pleats", "printed in three inks", "embroidered by hand", "painted as a fresco", "built like a puppet theater", "stitched like a saddle", "brushed with ink",
          "glued as a collage", "turned like pottery", "knitted", "sprayed on a wall", "drawn with chalk", "beaten out of metal", "gilded like an icon", "dipped in wax", "wired like a robot"]
WHERE = ["a harbor", "an attic", "a night train", "a circus", "a greenhouse garden", "a lighthouse", "a bakery", "a desert market", "a deep sea reef", "an old cinema", "a mountain village", "a tram station", "a forest", "a frozen lake", "a castle library", "a rooftop under the stars", "a clock tower",
         "a farm kitchen", "a haunted theater", "a rainy street", "a cave", "a laboratory"]
WHEN = ["at midnight", "at dawn", "in winter", "at noon in summer", "in autumn", "at dusk", "in the fog", "in the rain", "after a storm", "in the moonlight", "on a windy morning", "at sunset", "by candle light"]
MOODS = ["calm", "nervous", "cozy", "lonely", "playful", "strange", "elegant", "gloomy", "dreamy", "wild", "tender", "spooky", "cheerful", "quiet", "bold"]
