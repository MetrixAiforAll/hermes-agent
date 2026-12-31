"""Shared academy brochure, curriculum, schedule, and consent text."""

ACADEMY = "Hollywood AI Music and Acting Academy"

PLEDGE = [
    "You control whether your voice or likeness is scanned, copied, or used.",
    "Written consent must state the purpose, scope, pay, duration, and withdrawal process.",
    "You may request an accessible copy of an AI training or usage agreement.",
    "We will never keep a biometric, voice, or likeness sample after your written consent expires.",
]

TRACKS = {
    "Music": {
        "intro": "Production craft, songwriting, and responsible release decisions.",
        "courses": [
            ("Songwriting Lab", "Build strong melodies and lyrics with a repeatable writing process.", 6),
            ("Production and Mixing", "Arrange, record, edit, and mix songs for clear, balanced playback.", 8),
            ("Music for Picture", "Create cues that support dialogue, pacing, and emotional continuity.", 6),
            ("Rights and AI", "Document contributions, understand splits, and assess AI tool terms.", 4),
        ],
    },
    "Acting": {
        "intro": "On-camera performance, self-tapes, continuity, and digital likeness consent.",
        "courses": [
            ("Scene Study", "Develop objectives, tactics, beats, and truthful reactions.", 8),
            ("On-Camera Technique", "Work with marks, eyelines, props, lenses, and shot continuity.", 6),
            ("Self-Tape Lab", "Set up clean lighting, sound, framing, and slate materials.", 4),
            ("Likeness and Voice", "Review consent, scans, dubbing, digital doubles, and withdrawal terms.", 4),
        ],
    },
}

WEEK = [
    ("Monday", "Songwriting Lab", "Scene Study"),
    ("Tuesday", "Production and Mixing", "On-Camera Technique"),
    ("Wednesday", "Music for Picture", "Self-Tape Lab"),
    ("Thursday", "Rights and AI", "Likeness and Voice"),
    ("Friday", "Studio and review", "On-set review"),
]
