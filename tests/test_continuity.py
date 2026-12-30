import copy
import json
import random
import unittest

from spedicus.agent import cartoon, continuity, folk


def line(say, who="narrator", scene=1, **more):
    return {"say": say, "who": who, "scene": scene, **more}


def shot(place, who, does="stands", feels="calm", camera="push in", **more):
    """One picture, as cartoon.py directs it."""
    return {"place": place, "night": False, "who": who, "does": does, "feels": feels, "thing": "", "thing_does": "sits", "thing_feels": "calm", "size": "big", "camera": camera, "when": "", "shout": "",
            "alive": False, "speaker": "narrator", "also": "", **more}


# Each story: the lines, a storyboard that is good, and the slips that a careless small model would make in it: {line: (what it chose instead, the kind of fault)}.
# "grandma" and "kid" talk to each other: grandma stays on the left.
COOKIE = {
    "cast": {"cookie": {"alive": False}, "plate": {"alive": False}},
    "lines": [
        line("Grandma bakes one last cookie for the party."),
        line("The kid sneaks into the kitchen."),
        line("Is that cookie for me?", "kid"),
        line("No, sweetheart. It is for the mayor.", "grandma"),
        line("But the mayor never says thank you!", "kid"),
        line("That is true. She never does.", "grandma"),
        line("The kid looks at the floor and cries."),
        line("Grandma breaks the cookie in two."),
        line("One half for you, one half for me.", "grandma"),
        line("They laugh until the plate is empty.")],
    "shots": [
        shot("kitchen", "grandma", "holds", "happy", "zoom out", thing="cookie"),
        shot("kitchen", "grandma", "stands", "calm", "push in", **{"with": "kid"}, with_feels="calm", enters="with"),
        shot("kitchen", "grandma", "stands", "calm", "close on with", **{"with": "kid"}, with_feels="happy", speaker="kid"),
        shot("kitchen", "grandma", "stands", "calm", "close on face", **{"with": "kid"}, with_feels="surprised", speaker="grandma"),
        shot("kitchen", "grandma", "stands", "surprised", "zoom out", **{"with": "kid"}, with_feels="angry", speaker="kid"),
        shot("kitchen", "grandma", "thinks", "calm", "close on face", **{"with": "kid"}, with_feels="sad", speaker="grandma"),
        shot("kitchen", "kid", "cries", "sad", "close on face"),
        shot("kitchen", "grandma", "stands", "calm", "close on thing", thing="cookie", thing_does="breaks"),
        shot("kitchen", "grandma", "stands", "happy", "push in", **{"with": "kid"}, with_feels="happy", speaker="grandma"),
        shot("kitchen", "grandma", "laughs", "happy", "zoom out", **{"with": "kid"}, with_feels="happy", thing="plate")],
    "slips": {
        3: ({"with": "", "with_feels": "", "camera": "close on face"}, "speaker"),  # The kid asks, and we see grandma alone.
        4: ({"who": "kid", "with": "grandma", "camera": "push in"}, "side"),
        6: ({"place": "park"}, "place"),
        7: ({"feels": "happy", "does": "laughs"}, "feeling"),
        8: ({"thing": "", "camera": "zoom in"}, "thing")}}

LETTER = {
    "cast": {"letter": {"alive": False}, "boat": {"alive": False}, "storm": {"alive": False}},
    "lines": [
        line("Finn holds a letter for the queen.", place="street"),
        line("He says goodbye to his mom."),
        line("Come back before the winter!", "mom"),
        line("Finn walks through the dark forest.", scene=2, place="forest"),
        line("Something growls behind him.", scene=2),
        line("He runs as fast as he can.", scene=2),
        line("The next morning he reaches the sea.", scene=3, place="beach"),
        line("An old boat lies in the sand.", scene=3),
        line("Finn pushes the boat into the water.", scene=3),
        line("In the castle the queen opens the letter.", scene=4, place="living room"),
        line("You came all this way for me?", "queen", scene=4),
        line("I promised it to my mom.", "finn", scene=4)],
    "shots": [
        shot("street", "finn", "holds", "proud", "zoom out", thing="letter"),
        shot("street", "finn", "stands", "sad", "push in", **{"with": "mom"}, with_feels="sad"),
        shot("street", "finn", "stands", "calm", "close on with", **{"with": "mom"}, with_feels="sad", speaker="mom"),
        shot("forest", "finn", "walks", "scared", "zoom out", night=True, cut="fade"),
        shot("forest", "finn", "shakes", "scared", "close on face", night=True),
        shot("forest", "finn", "runs", "scared", "shake", night=True),
        shot("beach", "finn", "walks", "tired", "zoom out", cut="fade"),
        shot("beach", "finn", "points", "surprised", "push in", thing="boat"),
        shot("beach", "finn", "pushes", "calm", "zoom in", thing="boat"),
        shot("living room", "queen", "holds", "calm", "zoom out", thing="letter", cut="wipe"),
        shot("living room", "queen", "stands", "surprised", "push in", **{"with": "finn"}, with_feels="calm", speaker="queen"),
        shot("living room", "queen", "stands", "happy", "close on with", **{"with": "finn"}, with_feels="proud", speaker="finn")],
    "slips": {
        2: ({"with": "", "with_feels": ""}, "missing"),  # He says goodbye to nobody.
        4: ({"cut": ""}, "cut"),
        6: ({"night": False}, "night"),
        7: ({"night": True}, "night"),
        8: ({"thing": ""}, "thing"),
        12: ({"who": "finn", "with": "queen", "feels": "proud", "with_feels": "happy", "camera": "push in"}, "side")}}

FOX = {
    "cast": {"fox": {"alive": True}, "owl": {"alive": True}, "cheese": {"alive": False}},
    "lines": [
        line("A hungry fox finds a piece of cheese."),
        line("An owl sits high up in the tree."),
        line("That cheese is mine, little fox!", "owl"),
        line("I found it first.", "fox"),
        line("The fox runs away with the cheese."),
        line("She hides it under a tree."),
        line("The owl flies after her."),
        line("Shall we share it?", "fox"),
        line("The fox and the owl eat together.")],
    "shots": [
        shot("forest", "nobody", camera="zoom out", thing="fox", alive=True, thing_does="jumps", thing_feels="happy", also="cheese"),
        shot("forest", "nobody", camera="push in", thing="owl", alive=True, thing_feels="calm"),
        shot("forest", "nobody", camera="zoom in", thing="owl", alive=True, thing_does="talks", thing_feels="angry", also="fox", speaker="thing"),
        shot("forest", "nobody", camera="close on thing", thing="fox", alive=True, thing_does="talks", thing_feels="proud", speaker="thing"),
        shot("forest", "nobody", camera="zoom out", thing="fox", alive=True, thing_does="runs", thing_feels="scared", also="cheese"),
        shot("forest", "nobody", camera="push in", thing="fox", alive=True, thing_does="hides", thing_feels="calm"),
        shot("forest", "nobody", camera="zoom out", thing="owl", alive=True, thing_does="flies in", thing_feels="angry"),
        shot("forest", "nobody", camera="close on thing", thing="fox", alive=True, thing_does="talks", thing_feels="happy", speaker="thing"),
        shot("forest", "nobody", camera="zoom out", thing="fox", alive=True, thing_does="swallows", thing_feels="happy", also="owl")],
    "slips": {
        1: ({"who": "fox", "thing": "cheese", "also": "", "alive": False}, "drawn"),  # Nobody of that name can be dressed as a person.
        2: ({"thing": "cheese", "alive": False}, "missing"),
        3: ({"who": "you", "thing": "fox", "also": ""}, "speaker"),
        5: ({"place": "sea"}, "place"),
        6: ({"thing": "cheese", "alive": False}, "missing"),
        8: ({"thing": "owl"}, "speaker"),
        9: ({"also": ""}, "missing")}}

NOISE = {
    "cast": {"cat": {"alive": True}, "lamp": {"alive": False}, "fridge": {"alive": False}},
    "lines": [
        line("One night the kid hears a noise."),
        line("The kid sits up in bed."),
        line("Dad! There is a monster!", "kid"),
        line("Dad comes in with a lamp."),
        line("Monsters are afraid of lamps.", "dad"),
        line("They walk to the kitchen.", scene=2),
        line("Dad opens the fridge.", scene=2),
        line("The cat looks at them.", scene=2),
        line("So you are the monster.", "dad", scene=2),
        line("The next morning the cat gets breakfast in bed.", scene=3)],
    "shots": [
        shot("bedroom", "kid", "sleeps", "surprised", "zoom out", night=True),
        shot("bedroom", "kid", "shakes", "scared", "close on face", night=True),
        shot("bedroom", "kid", "stands", "scared", "push in", night=True, speaker="kid"),
        shot("bedroom", "kid", "stands", "surprised", "zoom out", night=True, **{"with": "dad"}, with_feels="tired", enters="with", thing="lamp", thing_does="glows"),
        shot("bedroom", "kid", "stands", "surprised", "close on with", night=True, **{"with": "dad"}, with_feels="proud", speaker="dad"),
        shot("kitchen", "kid", "walks", "scared", "zoom out", night=True, **{"with": "dad"}, with_feels="calm", cut="wipe"),
        shot("kitchen", "dad", "points", "calm", "push in", night=True, thing="fridge"),
        shot("kitchen", "nobody", camera="close on thing", night=True, thing="cat", alive=True, thing_feels="surprised"),
        shot("kitchen", "dad", "laughs", "happy", "push in", night=True, thing="cat", alive=True, thing_feels="calm", speaker="dad"),
        shot("bedroom", "kid", "stands", "happy", "zoom out", thing="cat", alive=True, thing_feels="happy", cut="fade")],
    "slips": {
        2: ({"night": False}, "night"),
        3: ({"who": "dad", "feels": "scared"}, "speaker"),
        5: ({"feels": "surprised", "camera": "close on face"}, "speaker"),  # He speaks, and only the kid is seen.
        6: ({"night": False}, "night"),
        8: ({"thing": "fridge", "alive": False}, "missing"),
        10: ({"night": True}, "night")}}

SCHOOL = {
    "cast": {"dragon costume": {"alive": False}, "curtain": {"alive": False}},
    "lines": [
        line("Everybody is at school for the big play."),
        line("The teacher claps her hands."),
        line("Where is our dragon?", "teacher"),
        line("Ben is sick today.", "mia"),
        line("I can be the dragon!", "boss"),
        line("The children laugh."),
        line("The boss puts on the dragon costume."),
        line("The curtain opens."),
        line("The boss trips and falls into the curtain."),
        line("Mia is so happy that she cheers.")],
    "people": {"mia": {"age": "kid", "build": "slim", "hair": "#2b2330", "cut": "braids", "top": "#e8432e", "legs": "#33406e", "shoe": "#ffd83b", "wear": "tee"},
               "ben": {"age": "kid", "build": "round", "hair": "#c9772a", "cut": "curly", "top": "#4aa3ff", "legs": "#33406e", "shoe": "#ffd83b", "wear": "hoodie"}},
    "shots": [
        shot("school", "teacher", "stands", "proud", "zoom out", crowd={"who": ["kid", "mia", "boss", "friend"], "way": "stands", "where": "none", "thing": "", "feels": "happy"}),
        shot("school", "teacher", "cheers", "happy", "push in"),
        shot("school", "teacher", "stands", "surprised", "zoom in", **{"with": "mia"}, with_feels="calm", speaker="teacher"),
        shot("school", "teacher", "stands", "surprised", "close on with", **{"with": "mia"}, with_feels="sad", speaker="mia"),
        shot("school", "teacher", "stands", "surprised", "push in", **{"with": "boss"}, with_feels="proud", speaker="boss"),
        shot("school", "kid", "laughs", "happy", "zoom out", **{"with": "mia"}, with_feels="happy"),
        shot("school", "boss", "holds", "proud", "push in", thing="dragon costume"),
        shot("school", "nobody", camera="close on thing", thing="curtain", thing_does="shakes"),
        shot("school", "boss", "falls", "scared", "shake", thing="curtain"),
        shot("school", "mia", "cheers", "happy", "zoom out")],
    "slips": {
        2: ({"who": "you"}, "missing"),
        4: ({"who": "ben", "with": "", "feels": "sad", "camera": "push in"}, "speaker"),  # The one who is sick at home says so himself.
        5: ({"speaker": "mia", "with": "mia"}, "speaker"),
        7: ({"thing": ""}, "thing"),
        9: ({"who": "teacher"}, "missing"),
        10: ({"feels": "sad", "does": "cries"}, "feeling")}}

ALONE = {
    "cast": {"flower": {"alive": False}, "rocket": {"alive": False}, "radio": {"alive": False}},
    "lines": [
        line("The astronaut is alone on the moon."),
        line("Her rocket is broken."),
        line("She calls home on the radio."),
        line("We cannot hear you.", "boss"),
        line("She cries a little."),
        line("Then she sees a flower."),
        line("A flower on the moon!", "astronaut"),
        line("She picks up the flower."),
        line("She dances with it under the stars."),
        line("Now she is not alone.")],
    "shots": [
        shot("space", "astronaut", "stands", "calm", "zoom out", night=True),
        shot("space", "astronaut", "looks closely", "scared", "push in", night=True, thing="rocket", thing_does="shakes"),
        shot("space", "astronaut", "calls", "calm", "zoom in", night=True, thing="radio"),
        shot("space", "astronaut", "calls", "scared", "close on face", night=True, speaker="boss"),
        shot("space", "astronaut", "cries", "sad", "push in", night=True),
        shot("space", "astronaut", "stands", "surprised", "zoom in", night=True, thing="flower", thing_does="grows"),
        shot("space", "astronaut", "stands", "happy", "close on face", night=True, speaker="astronaut"),
        shot("space", "astronaut", "holds", "happy", "push in", night=True, thing="flower"),
        shot("space", "astronaut", "cheers", "happy", "zoom out", night=True, thing="flower"),
        shot("space", "astronaut", "holds", "happy", "zoom out", night=True, thing="flower")],
    "slips": {
        1: ({"camera": "close on face"}, "camera"),
        2: ({"thing": "", "camera": "push in"}, "thing"),
        5: ({"feels": "proud", "camera": "zoom in", "does": "laughs"}, "feeling"),
        6: ({"who": "nobody"}, "missing"),
        7: ({"place": "park"}, "place"),
        8: ({"does": "sleeps", "thing": ""}, "thing"),
        10: ({"thing": "rocket", "size": "small", "who": "boss"}, "missing")}}

STORIES = {"cookie": COOKIE, "letter": LETTER, "fox": FOX, "noise": NOISE, "school": SCHOOL, "alone": ALONE}


def careless(story):
    return [{**s, **story["slips"].get(n, ({},))[0]} for n, s in enumerate(story["shots"], 1)]


# ---- three more sets, each written when the rules were finished for the time being, to see how they do on stories that they were not made with. The numbers of that first time
# are in the commit; since then the rules know them as well. ----

BUS = {  # Dialogue. No scene numbers, as the small model may leave them out.
    "names": ["leo", "nora"],
    "cast": {"umbrella": {"alive": False}, "sandwich": {"alive": False}},
    "lines": [
        line("Leo and Nora wait in the rain.", scene=None),
        line("You forgot the umbrella again.", "nora", None),
        line("I thought you had it!", "leo", None),
        line("Nora rolls her eyes.", scene=None),
        line("What do you have in your bag, then?", "nora", None),
        line("Leo pulls out a sandwich.", scene=None),
        line("It is cheese. Do you want half?", "leo", None),
        line("Nora is angry, but she is also hungry.", scene=None),
        line("They hold the sandwich over their heads.", scene=None),
        line("Best umbrella ever.", "nora", None)],
    "shots": [
        shot("street", "leo", "shakes", "sad", "zoom out", **{"with": "nora"}, with_feels="sad"),
        shot("street", "leo", "stands", "embarrassed", "push in", **{"with": "nora"}, with_feels="angry", speaker="nora"),
        shot("street", "leo", "stands", "surprised", "close on face", **{"with": "nora"}, with_feels="angry", speaker="leo"),
        shot("street", "nora", "stands", "disgusted", "zoom in"),
        shot("street", "leo", "thinks", "embarrassed", "push in", **{"with": "nora"}, with_feels="angry", speaker="nora"),
        shot("street", "leo", "holds", "proud", "zoom in", thing="sandwich"),
        shot("street", "leo", "holds", "happy", "push in", **{"with": "nora"}, with_feels="surprised", thing="sandwich", speaker="leo"),
        shot("street", "nora", "stands", "angry", "close on face"),
        shot("street", "leo", "holds", "happy", "zoom out", **{"with": "nora"}, with_feels="happy", thing="sandwich"),
        shot("street", "leo", "laughs", "happy", "close on with", **{"with": "nora"}, with_feels="proud", speaker="nora")],
    "slips": {
        2: ({"who": "leo", "with": "", "with_feels": "", "camera": "close on face"}, "speaker"),
        3: ({"who": "nora", "with": "leo", "feels": "angry", "with_feels": "surprised", "camera": "push in"}, "side"),
        4: ({"who": "leo"}, "missing"),
        6: ({"does": "stands", "thing": ""}, "thing"),
        7: ({"place": "kitchen"}, "place"),
        8: ({"feels": "happy", "does": "laughs"}, "feeling"),
        9: ({"thing": "umbrella"}, "thing"),
        10: ({"camera": "close on face"}, "speaker")}}

TRIP = {
    "names": [],
    "cast": {"suitcase": {"alive": False}, "crab": {"alive": True}, "ice cream": {"alive": False}},
    "lines": [
        line("Dad packs a giant suitcase."),
        line("We only go for one day, dear.", "mom"),
        line("The whole family squeezes into the car.", scene=2),
        line("Are we there yet?", "kid", 2),
        line("We are still in front of our house.", "dad", 2),
        line("Hours later they reach the beach.", scene=3),
        line("The kid buys an ice cream.", scene=3),
        line("A crab steals it at once.", scene=3),
        line("Give it back!", "kid", 3),
        line("That evening mom opens the suitcase at home.", scene=4),
        line("Surprise!", "crab", 4)],
    "shots": [
        shot("bedroom", "dad", "pushes", "tired", "zoom out", thing="suitcase", size="giant"),
        shot("bedroom", "dad", "stands", "embarrassed", "push in", **{"with": "mom"}, with_feels="surprised", speaker="mom", enters="with"),
        shot("car", "dad", "stands", "happy", "zoom out", **{"with": "mom"}, with_feels="tired", cut="wipe"),
        shot("car", "kid", "stands", "tired", "close on face", speaker="kid"),
        shot("car", "dad", "stands", "calm", "push in", speaker="dad"),
        shot("beach", "dad", "cheers", "happy", "zoom out", **{"with": "mom"}, with_feels="happy", cut="fade"),
        shot("beach", "kid", "holds", "happy", "push in", thing="ice cream"),
        shot("beach", "kid", "stands", "surprised", "zoom in", thing="crab", alive=True, thing_does="grabs", also="ice cream"),
        shot("beach", "kid", "runs", "angry", "shake", thing="crab", alive=True, thing_does="runs", speaker="kid"),
        shot("bedroom", "mom", "points", "tired", "zoom out", thing="suitcase", night=True, cut="fade"),
        shot("bedroom", "mom", "panics", "scared", "zoom in", thing="crab", alive=True, thing_does="talks", thing_feels="happy", also="suitcase", night=True, speaker="thing")],
    "slips": {
        1: ({"who": "you"}, "missing"),
        2: ({"with": "kid"}, "speaker"),
        3: ({"cut": "", "place": "car"}, "cut"),
        5: ({"place": "park"}, "place"),
        7: ({"thing": "suitcase"}, "thing"),
        8: ({"thing": "ice cream", "alive": False, "also": ""}, "missing"),
        9: ({"who": "dad"}, "speaker"),
        11: ({"thing": "suitcase", "alive": False, "also": ""}, "speaker")}}

DOG = {
    "names": [],
    "cast": {"dog": {"alive": True}, "penguin": {"alive": True}, "ball": {"alive": False}, "snowman": {"alive": False}},
    "lines": [
        line("Once there was a dog who had never seen snow.", place="garden"),
        line("One morning everything is white."),
        line("The dog sniffs at a snowman."),
        line("Behind the snowman stands a penguin."),
        line("You are standing on my roof.", "penguin"),
        line("Sorry! I did not see it.", "dog"),
        line("The penguin laughs and throws a ball."),
        line("The dog jumps as high as he can."),
        line("He misses it and lands on the snowman."),
        line("From then on they play every day.")],
    "shots": [
        shot("garden", "nobody", camera="zoom out", thing="dog", alive=True),
        shot("garden", "nobody", camera="push in", thing="dog", alive=True, thing_does="shakes", thing_feels="surprised"),
        shot("garden", "nobody", camera="zoom in", thing="dog", alive=True, also="snowman"),
        shot("garden", "nobody", camera="push in", thing="penguin", alive=True, thing_does="hides behind", also="snowman"),
        shot("garden", "nobody", camera="close on thing", thing="penguin", alive=True, thing_does="talks", thing_feels="angry", speaker="thing"),
        shot("garden", "nobody", camera="close on thing", thing="dog", alive=True, thing_does="talks", thing_feels="embarrassed", speaker="thing"),
        shot("garden", "nobody", camera="zoom out", thing="penguin", alive=True, thing_does="jumps", thing_feels="happy", also="ball"),
        shot("garden", "nobody", camera="shake", thing="dog", alive=True, thing_does="jumps", thing_feels="happy", also="ball"),
        shot("garden", "nobody", camera="zoom out", thing="dog", alive=True, thing_does="falls", thing_feels="surprised", also="snowman"),
        shot("garden", "nobody", camera="push in", thing="dog", alive=True, thing_does="runs", thing_feels="happy", also="penguin")],
    "slips": {
        3: ({"thing": "snowman", "alive": False, "also": ""}, "missing"),
        4: ({"thing": "dog"}, "missing"),
        5: ({"thing": "dog"}, "speaker"),
        6: ({"who": "dog", "thing": "", "camera": "close on face"}, "drawn"),
        7: ({"thing_feels": "angry"}, "feeling"),
        8: ({"place": "space"}, "place"),
        9: ({"night": True}, "night")}}

THIEF = {
    "names": [],
    "cast": {"painting": {"alive": False}, "dog": {"alive": True}, "flashlight": {"alive": False}},
    "lines": [
        line("It is midnight in the museum."),
        line("A burglar climbs through the window."),
        line("He carries a small flashlight."),
        line("Behind him something breathes."),
        line("Nice doggy.", "burglar"),
        line("The dog does not move."),
        line("The burglar gives him a piece of his sandwich."),
        line("Then the police officer runs in."),
        line("Hands up!", "police officer"),
        line("The burglar and the dog look at each other."),
        line("They run away together.")],
    "shots": [
        shot("hallway", "nobody", camera="zoom out", thing="painting", night=True),
        shot("hallway", "burglar", "climbs", "calm", "push in", night=True),
        shot("hallway", "burglar", "holds", "calm", "zoom in", thing="flashlight", night=True),
        shot("hallway", "burglar", "shakes", "scared", "close on face", night=True),
        shot("hallway", "burglar", "stands", "scared", "zoom out", thing="dog", alive=True, thing_feels="angry", night=True, speaker="burglar"),
        shot("hallway", "nobody", camera="close on thing", thing="dog", alive=True, thing_feels="angry", night=True),
        shot("hallway", "burglar", "gives", "happy", "push in", thing="dog", alive=True, thing_feels="happy", night=True),
        shot("hallway", "burglar", "stands", "surprised", "zoom out", **{"with": "police officer"}, with_feels="angry", night=True, enters="with"),
        shot("hallway", "burglar", "panics", "scared", "close on with", **{"with": "police officer"}, with_feels="angry", night=True, speaker="police officer"),
        shot("hallway", "burglar", "stands", "surprised", "push in", thing="dog", alive=True, thing_feels="surprised", night=True),
        shot("hallway", "burglar", "runs", "happy", "zoom out", thing="dog", alive=True, thing_does="runs", thing_feels="happy", night=True)],
    "slips": {
        1: ({"night": False}, "night"),
        2: ({"who": "you"}, "missing"),
        3: ({"thing": ""}, "thing"),
        4: ({"place": "forest"}, "place"),
        6: ({"thing": "painting", "alive": False}, "missing"),
        8: ({"who": "nobody", "with": ""}, "missing"),
        9: ({"who": "burglar", "with": "", "camera": "close on face"}, "speaker"),
        10: ({"night": False}, "night")}}

MARKET = {
    "names": ["ada"],
    "cast": {"pumpkin": {"alive": False}, "horse": {"alive": True}, "crown": {"alive": False}},
    "lines": [
        line("The whole village comes to the market."),
        line("Ada sells a pumpkin as big as a horse."),
        line("How much is it?", "king"),
        line("One crown.", "ada"),
        line("The king takes off his crown and smiles."),
        line("The farmer and the cook lift the pumpkin."),
        line("It rolls down the hill."),
        line("Everybody runs after it."),
        line("My pumpkin!", "king"),
        line("Ada puts on the crown."),
        line("Now I am the queen, right?", "ada")],
    "shots": [
        shot("street", "ada", "stands", "calm", "zoom out", crowd={"who": ["farmer", "cook", "teacher", "kid"], "way": "walks", "where": "none", "thing": "", "feels": "happy"}),
        shot("street", "ada", "points", "proud", "push in", thing="pumpkin", size="giant"),
        shot("street", "ada", "stands", "surprised", "zoom in", **{"with": "king"}, with_feels="calm", speaker="king"),
        shot("street", "ada", "stands", "proud", "close on face", **{"with": "king"}, with_feels="calm", speaker="ada"),
        shot("street", "king", "holds", "happy", "push in", thing="crown"),
        shot("street", "farmer", "stands", "tired", "zoom out", **{"with": "cook"}, with_feels="tired", thing="pumpkin"),
        shot("street", "nobody", camera="shake", thing="pumpkin", thing_does="runs", size="giant"),
        shot("street", "king", "runs", "scared", "zoom out", thing="pumpkin", thing_does="runs"),
        shot("street", "king", "cries", "sad", "close on face", speaker="king"),
        shot("street", "ada", "holds", "happy", "push in", thing="crown"),
        shot("street", "ada", "stands", "proud", "zoom in", **{"with": "king"}, with_feels="sad", speaker="ada")],
    "slips": {
        2: ({"thing": "", "does": "sleeps"}, "thing"),
        3: ({"with": "farmer"}, "speaker"),
        4: ({"who": "king", "with": "ada", "camera": "zoom out"}, "side"),
        5: ({"feels": "angry"}, "feeling"),
        6: ({"with": "", "who": "king"}, "missing"),
        7: ({"thing": "crown"}, "missing"),
        9: ({"place": "bedroom", "night": True}, "place"),
        10: ({"who": "king"}, "missing")}}

GRANDPA = {
    "names": [],
    "cast": {"alarm clock": {"alive": False}, "teapot": {"alive": False}, "photo": {"alive": False}},
    "lines": [
        line("Grandpa sleeps in his chair."),
        line("The clock rings and rings."),
        line("Be quiet, you.", "grandpa"),
        line("He makes tea for two."),
        line("But the other cup stays empty."),
        line("He misses grandma very much."),
        line("Grandpa takes the old photo from the wall."),
        line("Good morning, my love.", "grandpa"),
        line("Outside the sun comes up."),
        line("In the garden her roses are open.", scene=2),
        line("Grandpa laughs and waters them.", scene=2)],
    "shots": [
        shot("living room", "grandpa", "sleeps", "tired", "zoom out", night=True),
        shot("living room", "nobody", camera="close on thing", thing="alarm clock", thing_does="shakes", night=True),
        shot("living room", "grandpa", "points", "angry", "push in", thing="alarm clock", night=True, speaker="grandpa"),
        shot("living room", "grandpa", "holds", "calm", "zoom in", thing="teapot", night=True),
        shot("living room", "grandpa", "looks closely", "sad", "push in", night=True),
        shot("living room", "grandpa", "cries", "sad", "close on face", night=True),
        shot("living room", "grandpa", "holds", "sad", "zoom out", thing="photo", night=True),
        shot("living room", "grandpa", "holds", "calm", "push in", thing="photo", night=True, speaker="grandpa"),
        shot("living room", "grandpa", "stands", "surprised", "zoom out"),
        shot("garden", "grandpa", "stands", "happy", "push in", cut="wipe"),
        shot("garden", "grandpa", "laughs", "happy", "zoom out")],
    "slips": {
        2: ({"thing": "teapot"}, "missing"),
        3: ({"who": "you"}, "speaker"),
        6: ({"feels": "happy", "does": "cheers", "with": "grandma"}, "feeling"),
        7: ({"thing": ""}, "thing"),
        8: ({"camera": "zoom in", "thing": "", "does": "stands"}, "thing"),
        9: ({"night": True}, "night"),
        10: ({"cut": ""}, "cut"),
        11: ({"feels": "angry"}, "feeling")}}

CATYOU = {  # Told to "you", as the cartoons are.
    "names": [],
    "cast": {"cat": {"alive": True}, "doorbell": {"alive": False}, "cat food": {"alive": False}},
    "lines": [
        line("You forgot to feed the cat.", scene=None),
        line("It sits on your face. At three in the morning.", scene=None),
        line("You hide under the blanket.", scene=None),
        line("So you lock it out of the bedroom.", scene=None),
        line("It rings the doorbell. All night.", scene=None),
        line("You had one job.", "cat", None),
        line("You run for the cat food. The bag is empty.", scene=None),
        line("Fine. You give it your own dinner.", scene=None),
        line("It sniffs once. And it walks away.", scene=None),
        line("Now you are hungry. And you sit on its face.", scene=None)],
    "shots": [
        shot("kitchen", "you", "stands", "surprised", "zoom in", thing="cat", alive=True, thing_feels="angry"),
        shot("bedroom", "you", "sleeps", "tired", "shake", thing="cat", alive=True, thing_does="falls", size="giant", night=True),
        shot("bedroom", "you", "hides", "scared", "push in", thing="cat", alive=True, night=True),
        shot("bedroom", "you", "locks the door", "angry", "zoom out", thing="cat", alive=True, thing_feels="sad", night=True),
        shot("hallway", "nobody", camera="push in", thing="cat", alive=True, thing_does="knocks at the door", thing_feels="angry", night=True),
        shot("hallway", "you", "stands", "embarrassed", "close on thing", thing="cat", alive=True, thing_does="talks", thing_feels="angry", night=True, speaker="thing"),
        shot("kitchen", "you", "runs", "scared", "zoom out", thing="cat food", night=True),
        shot("kitchen", "you", "gives", "tired", "push in", thing="cat", alive=True, thing_feels="calm", night=True),
        shot("kitchen", "you", "cries", "sad", "zoom out", thing="cat", alive=True, thing_does="floats away", thing_feels="proud", night=True),
        shot("kitchen", "you", "sits down", "angry", "push in", thing="cat", alive=True, thing_feels="surprised", night=True)],
    "slips": {
        3: ({"night": False}, "night"),
        5: ({"place": "park"}, "place"),
        6: ({"thing": "doorbell", "alive": False}, "speaker"),
        7: ({"thing": ""}, "thing"),
        8: ({"thing": "cat food", "alive": False}, "missing")}}

CALL = {
    "names": ["lena"],
    "cast": {"phone": {"alive": False}, "cake": {"alive": False}, "bicycle": {"alive": False}},
    "lines": [
        line("Lena baked a cake for her friend's birthday."),
        line("Nobody came."),
        line("At eight o'clock her phone rang."),
        line("I am so sorry! My train is stuck.", "friend"),
        line("Oh. That is all right.", "lena"),
        line("She put the phone down and looked at the cake."),
        line("Then she had an idea."),
        line("Lena tied the cake to her bicycle.", scene=2, place="street"),
        line("She rode through the rain all evening.", scene=2, place="street"),
        line("The friend could not believe her eyes.", scene=3, place="bus"),
        line("Happy birthday!", "lena", 3, place="bus")],
    "shots": [
        shot("kitchen", "lena", "holds", "happy", "zoom out", thing="cake"),
        shot("kitchen", "lena", "sits down", "sad", "push in"),
        shot("kitchen", "lena", "stands", "surprised", "zoom in", thing="phone", thing_does="shakes"),
        shot("kitchen", "lena", "calls", "sad", "close on face", speaker="friend"),
        shot("kitchen", "lena", "calls", "sad", "push in", speaker="lena"),
        shot("kitchen", "lena", "stands", "sad", "zoom out", thing="cake"),
        shot("kitchen", "lena", "thinks", "surprised", "close on face"),
        shot("street", "lena", "pulls", "calm", "zoom out", thing="bicycle", also="cake", cut="wipe"),
        shot("street", "lena", "runs", "tired", "push in", thing="bicycle", night=True),
        shot("bus", "friend", "stands", "surprised", "zoom out", **{"with": "lena"}, with_feels="proud", night=True, cut="fade"),
        shot("bus", "friend", "stands", "happy", "close on with", **{"with": "lena"}, with_feels="happy", night=True, speaker="lena")],
    "slips": {
        3: ({"thing": ""}, "thing"),
        5: ({"who": "friend"}, "speaker"),
        6: ({"does": "holds", "thing": ""}, "thing"),
        8: ({"place": "kitchen", "cut": ""}, "place"),
        10: ({"who": "lena", "with": ""}, "missing"),
        11: ({"feels": "sad", "camera": "close on face"}, "speaker")}}

CAMP = {  # Three who talk, and one who leaves.
    "names": ["max", "ida"],
    "cast": {"tent": {"alive": False}, "bear": {"alive": True}, "marshmallow": {"alive": False}},
    "lines": [
        line("Max, Ida and their teacher sit in the forest at night."),
        line("Who wants the last marshmallow?", "teacher"),
        line("Me!", "max"),
        line("No, me!", "ida"),
        line("The teacher goes away to get more wood."),
        line("Max and Ida stare at the marshmallow."),
        line("A big bear steps out of the tent."),
        line("May I have it?", "bear"),
        line("Ida gives the bear the marshmallow."),
        line("Max hides behind her."),
        line("The teacher comes back and faints."),
        line("The next morning all four eat breakfast.", scene=2)],
    "shots": [
        shot("forest", "teacher", "stands", "happy", "zoom out", night=True, crowd={"who": ["max", "ida"], "way": "stands", "where": "none", "thing": "", "feels": "happy"}),
        shot("forest", "teacher", "holds", "happy", "push in", night=True, thing="marshmallow", speaker="teacher"),
        shot("forest", "max", "jumps", "happy", "zoom in", night=True, **{"with": "ida"}, with_feels="angry", speaker="max"),
        shot("forest", "max", "stands", "angry", "close on with", night=True, **{"with": "ida"}, with_feels="angry", speaker="ida"),
        shot("forest", "teacher", "walks", "calm", "zoom out", night=True),
        shot("forest", "max", "looks closely", "calm", "push in", night=True, **{"with": "ida"}, with_feels="calm", thing="marshmallow"),
        shot("forest", "nobody", camera="shake", night=True, thing="bear", alive=True, thing_does="jumps", also="tent"),
        shot("forest", "ida", "stands", "surprised", "zoom in", night=True, thing="bear", alive=True, thing_does="talks", speaker="thing"),
        shot("forest", "ida", "gives", "calm", "push in", night=True, thing="bear", alive=True, thing_feels="happy", also="marshmallow"),
        shot("forest", "max", "hides", "scared", "zoom out", night=True, **{"with": "ida"}, with_feels="calm"),
        shot("forest", "teacher", "falls", "scared", "shake", night=True, thing="bear", alive=True),
        shot("forest", "teacher", "eats", "happy", "zoom out", thing="marshmallow", crowd={"who": ["max", "ida"], "way": "stands", "where": "none", "thing": "", "feels": "happy"}, cut="fade")],
    "slips": {
        3: ({"who": "ida", "with": ""}, "speaker"),
        4: ({"who": "ida", "with": "max", "camera": "zoom out"}, "side"),
        6: ({"with": "teacher"}, "left"),
        7: ({"thing": "tent", "alive": False, "also": ""}, "missing"),
        9: ({"who": "teacher"}, "missing"),
        10: ({"who": "ida", "with": "", "does": "sleeps"}, "missing"),
        12: ({"night": True}, "night")}}

STAGE = {
    "names": ["zoe"],
    "cast": {"violin": {"alive": False}, "mouse": {"alive": True}, "curtain": {"alive": False}},
    "lines": [
        line("Zoe is afraid of the stage."),
        line("Behind the curtain she holds her violin and shivers."),
        line("What if I play a wrong note?", "zoe"),
        line("Then I will squeak louder.", "mouse"),
        line("A tiny mouse sits on her shoe."),
        line("The curtain opens. Hundreds of people look at her."),
        line("Zoe closes her eyes and plays."),
        line("One note is wrong. The mouse squeaks."),
        line("Everybody laughs and claps."),
        line("After the show the queen shakes her hand.", scene=2),
        line("I liked the squeak best.", "queen", 2),
        line("Zoe winks at the mouse.", scene=2)],
    "shots": [
        shot("school", "zoe", "stands", "scared", "zoom out"),
        shot("school", "zoe", "holds", "scared", "push in", thing="violin"),
        shot("school", "zoe", "holds", "scared", "close on face", thing="violin", speaker="zoe"),
        shot("school", "zoe", "stands", "surprised", "zoom in", thing="mouse", alive=True, thing_does="talks", thing_feels="proud", speaker="thing"),
        shot("school", "nobody", camera="close on thing", thing="mouse", alive=True, thing_feels="happy", size="small"),
        shot("school", "zoe", "stands", "scared", "zoom out", crowd={"who": ["kid", "mom", "dad", "teacher"], "way": "stares", "where": "none", "thing": "", "feels": "calm"}, thing="curtain", thing_does="shakes"),
        shot("school", "zoe", "holds", "calm", "push in", thing="violin"),
        shot("school", "zoe", "holds", "embarrassed", "zoom in", thing="violin", also="mouse"),
        shot("school", "zoe", "stands", "surprised", "zoom out", crowd={"who": ["kid", "mom", "dad", "teacher"], "way": "jumps", "where": "none", "thing": "", "feels": "happy"}),
        shot("school", "zoe", "stands", "proud", "push in", **{"with": "queen"}, with_feels="happy", cut="fade"),
        shot("school", "zoe", "stands", "happy", "close on with", **{"with": "queen"}, with_feels="happy", speaker="queen"),
        shot("school", "zoe", "stands", "happy", "zoom in", thing="mouse", alive=True, thing_feels="happy")],
    "slips": {
        1: ({"feels": "happy", "does": "cheers"}, "feeling"),
        2: ({"thing": ""}, "thing"),
        4: ({"thing": "violin", "alive": False}, "speaker"),
        5: ({"thing": "violin", "alive": False}, "missing"),
        7: ({"place": "sea"}, "place"),
        8: ({"night": True}, "night"),
        10: ({"with": "boss"}, "missing"),
        11: ({"who": "queen", "with": "zoe", "camera": "zoom out"}, "side"),
        12: ({"who": "queen"}, "missing")}}

def placed(say, who="narrator", n=1, place="park"):
    return line(say, who, n, place=place)

WIZARD = {
    "names": ["pip"],
    "cast": {"hat": {"alive": False}, "frog": {"alive": True}, "broom": {"alive": False}},
    "lines": [
        placed("The wizard has lost his hat."), placed("Without it he can only turn people into frogs."), placed("Can you help me, Pip?", "wizard"), placed("Only if you do not touch me.", "pip"),
        placed("Pip follows the footprints to an old farm.", n=2, place="farm"), placed("There, a frog is wearing the hat.", n=2, place="farm"), placed("I used to be a wizard too.", "frog", 2, "farm"),
        placed("Pip gives him a kiss on the nose.", n=2, place="farm"), placed("Nothing happens.", n=2, place="farm"), placed("The next day three friends fly over the sea on one broom.", n=3, place="beach"), placed("Slow down!", "frog", 3, "beach")],
    "shots": [
        shot("park", "wizard", "stands", "sad", "zoom out"), shot("park", "wizard", "stands", "embarrassed", "push in", thing="frog", alive=True, thing_does="flies in"),
        shot("park", "wizard", "stands", "sad", "zoom in", **{"with": "pip"}, with_feels="calm", speaker="wizard"), shot("park", "wizard", "stands", "sad", "close on with", **{"with": "pip"}, with_feels="scared", speaker="pip"),
        shot("farm", "pip", "walks", "calm", "zoom out", cut="wipe"), shot("farm", "pip", "points", "surprised", "push in", thing="frog", alive=True, also="hat"),
        shot("farm", "nobody", camera="close on thing", thing="frog", alive=True, thing_does="talks", thing_feels="sad", speaker="thing"), shot("farm", "pip", "hugs", "calm", "push in", thing="frog", alive=True, thing_feels="surprised"),
        shot("farm", "pip", "stands", "embarrassed", "zoom out", thing="frog", alive=True, thing_feels="sad"), shot("beach", "wizard", "cheers", "happy", "push in", **{"with": "pip"}, with_feels="scared", thing="broom", cut="fade"),
        shot("beach", "pip", "stands", "scared", "zoom in", thing="frog", alive=True, thing_does="talks", thing_feels="scared", speaker="thing")],
    "slips": {3: ({"with": "you"}, "ghost"), 4: ({"who": "pip", "with": "", "place": "school", "camera": "zoom out"}, "place"), 6: ({"thing": "hat", "alive": False, "also": ""}, "missing"), 7: ({"thing": "hat", "alive": False, "camera": "zoom in"}, "speaker"),
              8: ({"who": "wizard"}, "missing"), 10: ({"night": True, "cut": ""}, "night"), 11: ({"thing": "broom", "alive": False}, "speaker")}}

HOSPITAL = {
    "names": ["tess"],
    "cast": {"teddy bear": {"alive": False}, "balloon": {"alive": False}},
    "lines": [
        placed("Tess is in the hospital with a broken leg.", place="hospital"), placed("It is boring there, and the soup is cold.", place="hospital"), placed("How are we today?", "doctor", place="hospital"), placed("We are fine. My leg is not.", "tess", place="hospital"),
        placed("The doctor laughs and leaves.", place="hospital"), placed("At night Tess cannot sleep.", place="hospital"), placed("She hugs her teddy bear.", place="hospital"), placed("Then something taps on the window.", place="hospital"),
        placed("Dad floats outside with a balloon.", place="hospital"), placed("They said no visitors at the door!", "dad", place="hospital"), placed("Tess laughs so loudly that she forgets her leg.", place="hospital"), placed("A week later she walks home.", n=2, place="street")],
    "shots": [
        shot("hospital", "tess", "sleeps", "sad", "zoom out"), shot("hospital", "tess", "sits down", "disgusted", "close on face"), shot("hospital", "tess", "sits down", "calm", "push in", **{"with": "doctor"}, with_feels="happy", speaker="doctor", enters="with"),
        shot("hospital", "tess", "sits down", "angry", "close on face", **{"with": "doctor"}, with_feels="surprised", speaker="tess"), shot("hospital", "tess", "sits down", "calm", "zoom out", **{"with": "doctor"}, with_feels="happy", leaves="with"),
        shot("hospital", "tess", "sits down", "tired", "push in", night=True), shot("hospital", "tess", "hugs", "sad", "zoom in", night=True, thing="teddy bear"), shot("hospital", "tess", "hugs", "surprised", "close on face", night=True, thing="teddy bear"),
        shot("hospital", "dad", "holds", "happy", "zoom out", night=True, thing="balloon"), shot("hospital", "dad", "holds", "proud", "push in", night=True, thing="balloon", speaker="dad"), shot("hospital", "tess", "laughs", "happy", "zoom in", night=True, **{"with": "dad"}, with_feels="happy"),
        shot("street", "tess", "walks", "happy", "zoom out", **{"with": "dad"}, with_feels="happy", cut="fade")],
    "slips": {2: ({"place": "restaurant"}, "place"), 3: ({"with": "", "enters": ""}, "speaker"), 5: ({"who": "tess", "with": "", "leaves": ""}, "missing"), 7: ({"with": "doctor", "thing": ""}, "left"), 8: ({"night": False}, "night"),
              9: ({"thing": ""}, "thing"), 10: ({"who": "tess"}, "speaker"), 11: ({"feels": "sad", "does": "cries"}, "feeling"), 12: ({"cut": "", "night": True}, "cut")}}

RACE = {
    "names": [],
    "cast": {"snail": {"alive": True}, "horse": {"alive": True}, "carrot": {"alive": False}},
    "lines": [
        placed("The horse is the fastest animal on the farm.", place="farm"), placed("I bet I can beat you.", "snail", place="farm"), placed("The horse laughs until he falls over.", place="farm"), placed("The race begins at noon.", n=2, place="street"),
        placed("The horse runs so fast that nobody sees him.", n=2, place="street"), placed("The snail crawls along quietly.", n=2, place="street"), placed("But by the road lies a carrot.", n=2, place="street"), placed("The horse stops and eats.", n=2, place="street"),
        placed("He eats, and he sleeps, and he dreams of more carrots.", n=2, place="street"), placed("The snail crosses the line in the moonlight.", n=2, place="street"), placed("Did you put the carrot there?", "horse", 2, "street"), placed("Maybe.", "snail", 2, "street")],
    "shots": [
        shot("farm", "nobody", camera="zoom out", thing="horse", alive=True, thing_does="runs", thing_feels="proud"), shot("farm", "nobody", camera="push in", thing="snail", alive=True, thing_does="talks", thing_feels="proud", also="horse", speaker="thing"),
        shot("farm", "nobody", camera="shake", thing="horse", alive=True, thing_does="falls", thing_feels="happy"), shot("street", "nobody", camera="zoom out", thing="horse", alive=True, thing_does="jumps", also="snail", cut="wipe"),
        shot("street", "nobody", camera="push in", thing="horse", alive=True, thing_does="runs", thing_feels="proud"), shot("street", "nobody", camera="close on thing", thing="snail", alive=True, thing_feels="calm"),
        shot("street", "nobody", camera="zoom in", thing="carrot", thing_does="glows"), shot("street", "nobody", camera="push in", thing="horse", alive=True, thing_does="swallows", thing_feels="happy", also="carrot"),
        shot("street", "nobody", camera="zoom out", thing="horse", alive=True, thing_feels="tired"), shot("street", "nobody", camera="push in", thing="snail", alive=True, thing_does="runs", thing_feels="proud", night=True),
        shot("street", "nobody", camera="close on thing", thing="horse", alive=True, thing_does="talks", thing_feels="surprised", night=True, speaker="thing"), shot("street", "nobody", camera="close on thing", thing="snail", alive=True, thing_does="talks", thing_feels="happy", night=True, speaker="thing")],
    "slips": {2: ({"thing": "horse", "also": "", "speaker": "narrator"}, "speaker"), 3: ({"thing_feels": "sad"}, "feeling"), 4: ({"night": True}, "night"), 5: ({"who": "you", "does": "runs", "thing": "carrot", "alive": False}, "missing"), 6: ({"thing": "horse"}, "missing"),
              7: ({"thing": "snail", "alive": True}, "thing"), 9: ({"place": "space"}, "place"), 11: ({"night": False}, "night"), 12: ({"thing": "carrot", "alive": False}, "speaker")}}

MORE = {"bus": BUS, "trip": TRIP, "dog": DOG, "thief": THIEF, "market": MARKET, "grandpa": GRANDPA, "catyou": CATYOU, "call": CALL, "camp": CAMP, "stage": STAGE, "wizard": WIZARD, "hospital": HOSPITAL, "race": RACE}


def everybody(story):
    return [*folk.ready(), "finn", *story.get("people", {}), *story.get("names", ()), "nobody"]


def two(place="kitchen", left="mom", right="kid", camera="push in", **more):
    return shot(place, left, camera=camera, **{"with": right, "with_feels": "calm", **more})


class ContinuityTests(unittest.TestCase):
    people = [*folk.ready(), "mia", "finn", "nobody"]
    cast = {"cat": {"alive": True}, "lamp": {"alive": False}, "key": {"alive": False}, "letter": {"alive": False}}

    def film(self, *rows, **more):
        """The shots of these (line, shot), put right, and what was changed as (number, kind)."""
        lines, shots = [r[0] for r in rows], [r[1] for r in rows]
        made, _ = continuity.mend(lines, shots, self.cast, self.people, **more)
        return made, [(n, kind) for n, kind, _ in continuity.faults(lines, shots, self.cast, self.people, **more)]

    def stories(self):
        return [(name, story) for stories in (STORIES, MORE) for name, story in stories.items()]

    # ---- whole stories ----

    def test_a_good_storyboard_stays_as_it_is(self):
        for name, story in STORIES.items():
            made, notes = continuity.mend(story["lines"], story["shots"], story["cast"], everybody(story))
            self.assertEqual((name, notes), (name, []))
            self.assertEqual(made, story["shots"])

    def test_the_slips_of_a_careless_model_are_found_and_nothing_else(self):
        for name, story in STORIES.items():
            found = {n for n, _, _ in continuity.faults(story["lines"], careless(story), story["cast"], everybody(story))}
            self.assertEqual((name, found), (name, set(story["slips"])))

    def test_more_stories(self):
        caught = slips = 0
        for name, story in MORE.items():
            self.assertEqual((name, continuity.faults(story["lines"], story["shots"], story["cast"], everybody(story))), (name, []))
            found = {n for n, _, _ in continuity.faults(story["lines"], careless(story), story["cast"], everybody(story))}
            self.assertLessEqual(found, set(story["slips"]), name)
            caught, slips = caught + len(found), slips + len(story["slips"])
        self.assertEqual(slips, 99)
        self.assertGreaterEqual(caught, 96)  # Two of the others are none: those who talk had been turned round before, and stay that way.

    def test_what_was_put_right_is_right(self):
        for name, story in self.stories():
            made, notes = continuity.mend(story["lines"], careless(story), story["cast"], everybody(story))
            self.assertTrue(notes)
            self.assertEqual((name, continuity.faults(story["lines"], made, story["cast"], everybody(story))), (name, []))

    def test_a_film_that_grows_comes_out_the_same(self):
        for _, story in self.stories():
            lines, shots, cast, people = story["lines"], careless(story), story["cast"], everybody(story)
            whole, notes = continuity.mend(lines, shots, cast, people, more=True)
            live, one_by_one, told = continuity.Supervisor(cast, people), [], []
            for n, (said, seen) in enumerate(zip(lines, shots)):
                made, found = live.mend(said, seen)
                self.assertEqual(made, whole[n])
                again, more = continuity.mend_next(said, seen, lines[:n], one_by_one, cast, people)
                self.assertEqual(again, whole[n])
                self.assertEqual(continuity.mend(lines[:n + 1], shots[:n + 1], cast, people, more=True)[0], whole[:n + 1])
                one_by_one.append(again)
                told += more
            self.assertEqual(told, notes)

    # ---- one rule after the other ----

    def test_who_speaks_is_seen_and_the_camera_is_on_them(self):
        made, found = self.film((line("Mom sits at the table."), shot("kitchen", "mom")), (line("I am hungry.", "kid"), shot("kitchen", "mom", speaker="kid")),
                                (line("Then eat something.", "mom"), two(camera="close on with", speaker="mom")))
        self.assertEqual((made[1]["who"], made[1]["with"], made[2]["camera"]), ("mom", "kid", "close on face"))
        self.assertEqual(found, [(2, "speaker"), (3, "speaker")])

    def test_a_voice_on_the_phone_has_no_face(self):
        for before, does in (("The phone rings.", "stands"), ("Mia waits in the kitchen.", "calls"), ("There is a voice behind the door.", "stands")):
            made, found = self.film((line(before), shot("kitchen", "mia")), (line("I will be late.", "dad"), shot("kitchen", "mia", does, "sad", "zoom in", speaker="dad")))
            self.assertEqual((made[1]["who"], found), ("mia", []), before)

    def test_two_who_talk_keep_their_sides(self):
        made, found = self.film((line("Mom looks at the kid."), two()), (line("Did you do that?", "mom"), two(camera="zoom in", speaker="mom")),
                                (line("No, it was the cat.", "kid"), shot("kitchen", "kid", "points", "embarrassed", "zoom out", **{"with": "mom"}, with_feels="angry", speaker="kid")))
        self.assertEqual(found, [(3, "side")])
        self.assertEqual({k: made[2][k] for k in ("who", "feels", "does", "with", "with_feels", "with_does")},
                         {"who": "mom", "feels": "angry", "does": "stands", "with": "kid", "with_feels": "embarrassed", "with_does": "points"})

    def test_a_new_scene_may_turn_them_round(self):
        _, found = self.film((line("Mom looks at the kid."), two()), (line("Come with me!", "mom"), two(camera="zoom in", speaker="mom")),
                             (line("The kid and mom walk to the park.", scene=2), two("park", "kid", "mom", "zoom out", cut="wipe")), (line("It is nice here.", "kid", 2), two("park", "kid", "mom", speaker="kid")))
        self.assertEqual(found, [])

    def test_who_left_is_gone_until_they_come_back(self):
        rows = [(line("Dad and Mia sit in the kitchen."), two("kitchen", "mia", "dad")), (line("Dad goes home."), two("kitchen", "mia", "dad", "zoom out", leaves="with")),
                (line("Mia looks at the lamp."), two("kitchen", "mia", "dad", "zoom in", thing="lamp")), (line("Then Dad comes back."), two("kitchen", "mia", "dad", "push in", enters="with"))]
        made, found = self.film(*rows)
        self.assertEqual(found, [(3, "left")])
        self.assertEqual([s["with"] for s in made], ["dad", "dad", "", "dad"])

    def test_the_hero_who_runs_away_is_not_gone_for_the_film(self):
        _, found = self.film((line("Mia is in the forest."), shot("forest", "mia")), (line("She runs away."), shot("forest", "mia", "runs", "scared", "zoom out")),
                             (line("It is quiet."), shot("forest", "mia", "stands", "tired")))
        self.assertEqual(found, [])

    def test_he_and_she_are_the_last_ones_of_their_kind(self):
        made, found = self.film((line("Grandma meets the king."), shot("park", "grandma", "stands", "surprised", **{"with": "king"}, with_feels="proud")),
                                (line("He bows."), shot("park", "nobody", camera="zoom in")), (line("She laughs."), shot("park", "nobody", camera="zoom out")))
        self.assertEqual([s["who"] for s in made], ["grandma", "king", "grandma"])
        self.assertEqual({n for n, _ in found}, {2, 3})

    def test_a_name_that_is_only_mentioned_brings_nobody(self):
        for say in ("Mia thinks of grandma.", "Mia misses her dad.", "Mia takes the key of the king.", "Mia looks for the cat.", "Mia wants a lamp.", "There is no key.", "The cat is gone.", "Mia hears about the king.", "Mia opens grandma's door."):
            made, _ = self.film((line(say), shot("bedroom", "mia", "thinks", "calm", thing="key" if "takes" in say else "")))
            self.assertEqual((made[0].get("with", ""), made[0]["thing"]), ("", "key" if "takes" in say else ""), say)

    def test_who_does_something_and_who_is_only_there(self):
        read = continuity.Supervisor(self.cast, self.people).read
        for say, acts, meets in (("The cat follows Mia.", ["cat"], ["mia"]), ("Behind the tree stands the king.", ["king"], []), ("Here comes the cook!", ["cook"], []), ("They cook soup.", [], []), ("Her friend Mia laughs.", ["mia"], []),
                                 ("Mia, the king and the cat dance.", ["mia", "king", "cat"], []), ("The king's hat falls.", [], []), ("Mia asks, \"Where is grandpa?\"", ["mia"], []), ("Mia tells the king about the cat.", ["mia"], ["king"])):
            told = read({"say": say, "who": "narrator"})
            self.assertEqual((told.acts, told.meets), (acts, meets), say)

    def test_place_and_light_stay_until_a_line_goes_somewhere(self):
        made, found = self.film((line("One night Mia wakes up."), shot("bedroom", "mia", night=True)), (line("Something is there."), shot("park", "mia", camera="zoom in")),
                                (line("She dreams of the moon."), shot("space", "mia", "thinks", camera="zoom out", night=True)), (line("She sees nothing."), shot("bedroom", "mia", night=True)))
        self.assertEqual([(s["place"], s["night"]) for s in made], [("bedroom", True), ("bedroom", True), ("space", True), ("bedroom", True)])
        self.assertEqual({k for _, k in found}, {"place", "night"})

    def test_without_numbers_a_scene_begins_where_the_line_goes(self):
        def bare(say):
            return {"say": say, "who": "narrator"}
        made, found = self.film((bare("Mia is in the kitchen."), shot("kitchen", "mia")), (bare("Mia walks to the forest."), shot("kitchen", "mia", "walks", camera="zoom out")),
                                (bare("The next morning she is still there."), shot("forest", "mia", night=True)))
        self.assertEqual([(s["place"], s["night"], s.get("cut", "")) for s in made], [("kitchen", False, ""), ("forest", False, "wipe"), ("forest", False, "fade")])

    def test_never_the_same_framing_three_times(self):
        rows = [(line(say), shot("park", "mia")) for say in ("Mia waits.", "A bird sings.", "Mia waits again.", "The wind blows.", "Nobody comes.")]
        made, found = self.film(*rows, more=True)
        self.assertEqual(found, [(3, "camera")])
        self.assertTrue(all(len({s["camera"] for s in made[n:n + 3]}) > 1 for n in range(3)))
        self.assertEqual(self.film(*rows[:3])[1], [])  # The last picture may stay as it is.

    def test_a_long_talk_is_seen_from_near_and_from_far(self):
        says = [("mom", "Where were you?"), ("kid", "In the garden."), ("mom", "All day?"), ("kid", "All day."), ("mom", "And your homework?"), ("kid", "The cat ate it."), ("mom", "Again?"), ("kid", "It was a big cat.")]
        made, _ = self.film(*((line(say, who), two(camera=("push in", "zoom out", "zoom in")[n % 3], speaker=who)) for n, (who, say) in enumerate(says)), more=True)
        cameras = [s["camera"] for s in made]
        self.assertTrue({"close on face", "close on with"} & set(cameras))
        for (who, _), camera in zip(says, cameras):
            self.assertIn(camera, ("push in", "zoom out", "zoom in", "close on face" if who == "mom" else "close on with"))
        made, _ = self.film(*((line(say, who), two(camera="push in" if not n else "close on face" if who == "mom" else "close on with", speaker=who)) for n, (who, say) in enumerate(says)), more=True)
        self.assertTrue(any(s["camera"] not in continuity.CLOSE for s in made[1:]))

    def test_a_face_does_not_laugh_in_a_sad_line(self):
        made, found = self.film((line("Mia is sad."), shot("park", "mia", "laughs", "happy")), (line("The wind blows."), shot("park", "mia", "stands", "happy", "zoom out")),
                                (line("Then she smiles."), shot("park", "mia", "stands", "happy", "zoom in")))
        self.assertEqual([s["feels"] for s in made], ["sad", "calm", "happy"])
        self.assertEqual(made[0]["does"], "cries")
        self.assertEqual(self.film((line("Mia is not afraid."), shot("park", "mia", "stands", "proud")))[1], [])

    def test_what_somebody_holds_stays_with_them(self):
        made, _ = self.film((line("Mia picks up the lamp."), shot("street", "mia", "holds", thing="lamp")), (line("She looks around."), shot("street", "mia", camera="zoom out")),
                            (line("She drops the lamp."), shot("street", "mia", camera="zoom in", thing="lamp", thing_does="falls")), (line("It is dark."), shot("street", "mia", night=True)))
        self.assertEqual([(s["does"], s["thing"]) for s in made], [("holds", "lamp"), ("holds", "lamp"), ("stands", "lamp"), ("stands", "")])

    def test_nobody_goes_to_bed_for_no_reason(self):
        made, found = self.film((line("Mia is in the park."), shot("park", "mia", "sleeps")), (line("She jumps."), shot("park", "mia", "climbs", camera="zoom out")))
        self.assertEqual([s["does"] for s in made], ["stands", "jumps"])
        self.assertEqual(self.film((line("Mia falls asleep."), shot("bedroom", "mia", "sleeps", "tired")), (line("It is quiet."), shot("bedroom", "mia", "sleeps", "tired", "zoom out")))[1], [])

    def test_an_animal_is_drawn_as_an_animal(self):
        made, _ = self.film((line("The cat finds a key."), shot("garden", "cat", thing="key")), (line("That is my key!", "cat"), shot("garden", "Mia", camera="close on face", thing="key", speaker="cat")))
        self.assertEqual([(s["who"], s["thing"], s["also"], s["alive"]) for s in made], [("nobody", "cat", "key", True), ("mia", "cat", "key", True)])
        self.assertEqual((made[1]["speaker"], made[1]["camera"]), ("thing", "close on thing"))

    def test_you_are_only_in_stories_that_are_told_to_you(self):
        self.assertEqual(self.film((line("You forgot to feed the cat."), shot("kitchen", "you", thing="cat", alive=True)), (line("It looks angry."), shot("kitchen", "you", camera="zoom in", thing="cat", alive=True, thing_feels="angry")))[1], [])
        made, _ = self.film((line("Mia is in the kitchen."), shot("kitchen", "mia")), (line("The door opens."), shot("kitchen", "you", camera="zoom in")))
        self.assertEqual(made[1]["who"], "mia")

    def test_the_music_does_not_flicker(self):
        made, _ = self.film(*((line("Mia waits."), shot("park", "mia", camera=camera, mood=mood)) for camera, mood in (("push in", "calm"), ("zoom in", "tense"), ("zoom out", "calm"), ("push in", "calm"))))
        self.assertEqual([s["mood"] for s in made], ["calm", "tense", "tense", "calm"])

    # ---- odd input ----

    def test_nothing_that_comes_in_makes_it_fall_over(self):
        dice = random.Random(4)
        junk = [None, "", 3, -1.5, True, [], {}, ["mia"], {"who": 1}, "mia", "MIA", "cat", "lamp", "nobody", "\u200b", "x" * 500, "close on with", "(", "[a", "\\", "The cat and Mia hug."]
        fields = [*shot("park", "mia"), "with", "with_feels", "with_does", "enters", "leaves", "cut", "caption", "mood", "scene", "crowd", "end"]
        for _ in range(1500):
            lines = [{k: dice.choice(junk) for k in ("say", "who", "scene", "place") if dice.random() < .8} if dice.random() < .9 else dice.choice(junk) for _ in range(dice.randrange(6))]
            shots = [{k: dice.choice(junk) for k in fields if dice.random() < .7} if dice.random() < .9 else dice.choice(junk) for _ in range(dice.randrange(6))]
            cast, people = dice.choice([self.cast, None, [], ["cat"], [{"name": "cat", "alive": True}, {"name": 3}], {"(": None, 4: 2}, "cat"]), dice.choice([self.people, None, (), {"mia": {}}, [None, "mia", 3], "mia"])
            made, notes = continuity.mend(lines, shots, cast, people)
            self.assertEqual(len(made), len(shots))
            self.assertTrue(all(isinstance(n, str) for n in notes))
            continuity.faults(lines, shots, cast, people)
        for odd in (None, 3, "story", {}):
            self.assertEqual(continuity.mend(odd, odd, odd, odd), ([], []))

    def test_any_mixture_of_slips_is_put_right_at_once(self):
        dice, options = random.Random(9), {"place": cartoon.PLACES, "night": [True, False], "who": ["you", "nobody", "kid", "grandma", "mia", "finn"], "with": ["", "kid", "mom", "boss"], "does": cartoon.ACTS, "feels": cartoon.FEELINGS,
                                           "camera": continuity.CAMERAS, "size": cartoon.SIZES, "thing_does": cartoon.MOVES, "cut": continuity.CUTS, "enters": ["", "who", "with"], "leaves": ["", "who", "with"], "mood": continuity.MOODS}
        for _, story in self.stories():
            for _ in range(20):
                shots = [{**s, **{k: dice.choice(v) for k, v in options.items() if dice.random() < .3}, "thing": dice.choice(["", s["thing"], *story["cast"]])} for s in story["shots"]]
                was = copy.deepcopy(shots)
                made, _ = continuity.mend(story["lines"], shots, story["cast"], everybody(story))
                self.assertEqual(shots, was)  # Copies are changed, and never what was given.
                json.dumps(made)
                self.assertEqual(continuity.faults(story["lines"], made, story["cast"], everybody(story)), [])
                for said, seen in zip(story["lines"], made):
                    self.assertIn(seen["place"], cartoon.PLACES)
                    self.assertFalse(seen["who"] != "nobody" and seen["does"] in ("holds", "eats") and not seen["thing"] and not seen["also"])

    def test_the_names_of_the_story_are_known(self):
        cast, names = {"bear": {"alive": True}, "squirrel": {"alive": True}, "stone": {"alive": False}}, {"bear": ["Bolo"], "squirrel": ["Fitz"]}
        film = continuity.Supervisor(cast, ("nobody",), names)
        for say, thing in (("Bolo pushed a stone into the crack.", "bear"), ("Fitz slept.", "squirrel")):
            seen, found = film.mend(line(say), shot("cave", "nobody", thing=thing, alive=True, thing_does="sits"))
            self.assertEqual(seen["thing"], thing)  # Without them, only the stone was in the first line, and the bear was thrown out of his own picture.


if __name__ == "__main__":
    unittest.main()
