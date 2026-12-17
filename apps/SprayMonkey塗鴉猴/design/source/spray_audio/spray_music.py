"""Arrange two 32-bar boom-bap loops using the existing CC0 recordings."""

# Each bar carries its own bass root and piano voicing (MIDI notes).
INTRO = (
    (38, (60, 65, 69)), (38, (60, 64, 65, 69)),
    (41, (60, 64, 69)), (43, (59, 65, 69)),
    (38, (60, 65, 69)), (36, (59, 64, 67)),
    (34, (57, 62, 65)), (33, (55, 61, 64)),
)
RESPONSE = (
    (38, (60, 64, 65, 69)), (41, (60, 64, 67, 69)),
    (43, (59, 62, 65, 69)), (43, (57, 60, 65, 67)),
    (36, (59, 62, 64, 67)), (34, (57, 60, 62, 65)),
    (40, (55, 58, 62)), (33, (55, 61, 65)),
)
BREAK = (
    (41, (57, 64, 67)), (41, (57, 60, 64)),
    (36, (59, 62, 67)), (36, (59, 64, 69)),
    (43, (58, 62, 65)), (43, (59, 62, 65)),
    (40, (55, 58, 62)), (33, (55, 61, 64)),
)
RETURN = (
    (38, (60, 65, 69)), (36, (59, 64, 67)),
    (35, (57, 62, 65)), (34, (57, 62, 65)),
    (43, (59, 62, 65)), (41, (57, 60, 64)),
    (33, (55, 61, 65)), (33, (55, 61, 64)),
)

# Phrases leave whole bars open for the foreground effects.
BASE_LEAD = (
    {1: ((2.75, 69), (3.5, 72)), 2: ((.5, 76), (2, 72), (3.25, 69)),
     5: ((1.25, 67), (2.75, 64)), 6: ((2.5, 65),)},
    {0: ((.75, 65), (2.75, 69)), 2: ((1.5, 71), (2.75, 74)),
     3: ((.5, 72), (2, 69)), 6: ((3.25, 67),), 7: ((.75, 64), (2, 61))},
    {2: ((2, 67),), 3: ((1.5, 64), (3.25, 62)), 5: ((.75, 62), (2.75, 65))},
    {0: ((1.75, 69), (3.5, 72)), 1: ((.75, 76), (2.5, 74)),
     3: ((1.5, 69), (2.75, 65)), 5: ((2.25, 64),), 7: ((2.75, 61),)},
)
FEATURE_LEAD = (
    {0: ((.5, 69), (2.75, 72)), 1: ((1.5, 76),), 3: ((.75, 71), (3.25, 74)),
     4: ((.5, 77), (1.75, 76), (3, 72)), 6: ((1.5, 69),)},
    {1: ((.75, 72), (2.5, 76)), 2: ((1.75, 74),), 3: ((2.75, 69),),
     5: ((.5, 70), (2.25, 72)), 7: ((.75, 73), (2.25, 76))},
    {1: ((1.75, 69),), 3: ((2.75, 67),), 5: ((1.5, 71), (3.25, 74)),
     6: ((.5, 76), (2.75, 79)), 7: ((.75, 76), (2.5, 73))},
    {0: ((.5, 81), (1.75, 77), (3, 76)), 1: ((2.75, 72),),
     3: ((.75, 77), (2, 74)), 4: ((1.5, 71), (2.75, 74)),
     5: ((.5, 72), (2, 69)), 7: ((1.75, 64), (2.75, 73))},
)

KICKS = (
    ((0, 1.75, 2.5), (0, 2, 3.5)),
    ((0, 1.5, 2.75), (.5, 2, 3.5)),
    ((0, 2.5), (0, 2)),
    ((0, 1.75, 2.5, 3.5), (0, 1.5, 2.75)),
)
KEYS = ((.5, 2.75), (0, 1.75, 3.25), (0,), (.75, 2.5))
BACKBEATS = (
    ((1.04, 'snare', .070), (3.04, 'rim', .034)),
    ((1.04, 'rim', .038), (3.08, 'snare', .057)),
    ((1.08, 'snare', .052), (2.76, 'tek', .028)),
    ((2.06, 'rim', .041),),
)
# Isolated accents, written against the whole loop instead of each phrase.
BASE_ACCENTS = {4: ('rim', 3.04, .089), 13: ('snare', 2.56, .096),
                22: ('tek', 3.28, .078), 28: ('rim', 1.70, .085)}
FEATURE_ACCENTS = {5: ('snare', 3.24, .101), 12: ('rim', 1.62, .088),
                   20: ('tek', 2.78, .086), 27: ('snare', 2.38, .104)}
# Brass enters as a reply at three points in the free-spin score.
BRASS_REPLIES = {3: 0, 13: 1, 24: 0}


def arrange(studio, feature):
    studio.used = set()
    beat = 60 / (100 if feature else 90)
    chords = INTRO + RESPONSE + BREAK + RETURN
    lead = FEATURE_LEAD if feature else BASE_LEAD
    accents = FEATURE_ACCENTS if feature else BASE_ACCENTS
    mix = studio.new(len(chords) * 4 * beat)
    for index, (root, voicing) in enumerate(chords):
        section, bar = divmod(index, 8)

        def play(instrument, position, level, length, note=None, pan=0):
            studio.put(mix, instrument, (index * 4 + position) * beat,
                       level, length * beat, note=note, pan=pan, wrap=True)

        half_time = section == 2 and bar < 4
        for kick, position in enumerate(KICKS[section][bar % 2]):
            level = (.154, .089, .116, .069)[kick]
            play('bassdrum', position, level * (1.13 if feature else 1), .39)
        if index in accents:
            instrument, position, level = accents[index]
            play(instrument, position, level, .34, pan=-.12)
        else:
            rhythm = BACKBEATS[3 if half_time else (bar + section) % len(BACKBEATS)]
            for position, instrument, level in rhythm:
                play(instrument, position, level, .30, pan=-.13)
        hats = (0, 2.58) if half_time else (0, .58, 1.58, 2.58, 3.58)
        hat = 'shaker' if (section + bar // 2) % 2 else 'hat'
        for position in hats:
            play(hat, position, .024 if position % 1 else .015, .18, pan=.18)
        if feature and section != 2 and bar % 3 == 0:
            play('hat', 3.82, .019, .12, pan=-.18)

        play('bass', 0, .21, 1.35 if section == 2 else .9, root)
        if section != 2 or bar >= 4:
            play('bass', 1.75 if bar % 2 else 2.5, .15, .62, root + 7)
        if bar % 2:
            next_root = chords[(index + 1) % len(chords)][0]
            play('bass', 3.6, .115, .32, next_root + (2 if feature else 0))

        for stab, position in enumerate(KEYS[section]):
            for voice, note in enumerate(voicing):
                play('piano', position + .039 * voice, .052 if stab == 0 else .032,
                     1.65 if section == 2 else .82, note, pan=-.22)
        phrase = lead[section].get(bar, ())
        for note_index, (position, note) in enumerate(phrase):
            brass = feature and BRASS_REPLIES.get(index) == note_index
            instrument = 'brass' if brass else 'clarinet'
            level = .078 if brass else .052 - .007 * note_index
            play(instrument, position, level, .54 if brass else .86, note, pan=.20)

    name = 'bgm_feature' if feature else 'bgm_base'
    studio.write(name, mix, peak=-5.5, loop=True, bgm=True)
    studio.metrics[name]['arrangement'] = '32 bars; sparse whole-loop accents and softer backbeat; CC0 recordings'
