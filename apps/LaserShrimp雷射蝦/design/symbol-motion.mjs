const rest = [0, 0, 1, 1, 0];
const spring = [.16, .74, .27, 1];
const fall = [.42, 0, .82, .47];

// Time in ms, percentage of the sprite footprint, scale, and clockwise degrees.
const hits = {
  crystal: { apex: 435, landing: 715, poses: [
    [54, 2, 5, 1.06, .94, -5], [151, 7, -2, 1.03, 1.04, 11, spring],
    [340, 13, -36, .94, 1.19, -14, spring], [435, 11, -39, 1.02, 1.22, -10, fall],
    [715, 3, 6, 1.10, .91, 3, spring], [835, 0, -5, 1, 1.05, -2, spring], [1000, ...rest],
  ] },
  coil: { apex: 490, landing: 805, poses: [
    [78, 8, 8, 1.12, .84, -16, spring], [225, 15, -11, .94, 1.07, 35, spring],
    [410, 17, -26, 1.11, 1.15, 61, spring], [490, 16, -28, 1.16, 1.17, 66, fall],
    [805, 7, 8, 1.15, .84, 22, spring], [975, -1, -3, 1.01, 1.04, -8, spring], [1125, ...rest],
  ] },
  shell: { apex: 520, landing: 795, poses: [
    [82, 8, 12, 1.25, .65, -9], [169, 10, 8, 1.10, .79, -13, spring],
    [367, 10, -23, 1.26, 1.30, 11, spring], [520, 8, -38, 1.34, 1.36, 13, fall],
    [795, 2, 8, 1.18, .80, -6, spring], [949, 0, -6, 1.04, 1.09, 3, spring], [1080, ...rest],
  ] },
  capsule: { apex: 478, landing: 781, poses: [
    [65, 3, 10, .90, 1.13, -19, spring], [189, 11, -13, .83, 1.18, -36, spring],
    [362, 19, -36, 1.12, 1.05, 36, spring], [478, 17, -42, 1.09, 1.19, 62, fall],
    [781, 6, 7, 1.14, .85, 13, spring], [942, -2, -4, .99, 1.05, -13, spring], [1085, ...rest],
  ] },
  coral: { apex: 451, landing: 750, poses: [
    [86, 10, 12, 1.18, .71, 20, spring], [217, 0, -9, .93, 1.22, -28, spring],
    [375, -7, -26, .89, 1.30, -18, spring], [451, -5, -29, 1.06, 1.28, -6, fall],
    [750, 5, 7, 1.16, .87, 13, spring], [897, -4, -8, .96, 1.09, -12, spring],
    [1046, 2, 3, 1.03, .98, 5, spring], [1170, ...rest],
  ] },
  energy: { apex: 392, landing: 690, poses: [
    [66, 3, 13, 1.27, .68, -4], [130, -1, 10, 1.20, .71, 4, spring],
    [288, 4, -41, .87, 1.39, -4, spring], [392, 2, -46, 1.15, 1.26, 3, fall],
    [690, 0, 9, 1.24, .8, -3, spring], [810, 0, -12, .91, 1.14, 2, spring], [960, ...rest],
  ] },
  beacon: { apex: 512, landing: 825, poses: [
    [63, 6, 8, 1.14, .83, 10, spring], [151, 3, -4, .93, 1.10, -15, spring],
    [235, -1, 4, 1.06, .93, 11, spring], [421, 6, -31, 1.13, 1.24, -9, spring],
    [512, 3, -33, 1.12, 1.23, 2, fall], [825, 0, 5, 1.14, .88, -8, spring],
    [940, 0, -4, 1.03, 1.06, 5, spring], [1090, ...rest],
  ] },
  wild: { apex: 468, landing: 780, poses: [
    [68, 7, 9, 1.12, .80, -10, spring], [160, 11, -6, .82, 1.25, -17, spring],
    [356, 14, -24, 1.18, 1.21, 14, spring], [468, 11, -33, 1.28, 1.29, 7, fall],
    [780, 2, 7, 1.19, .85, -5, spring], [924, -1, -5, .97, 1.09, 2, spring], [1045, ...rest],
  ] },
};

const conversion = { contact: 320, poses: [
  [0, 0, 8, .45, .66, -20, spring],
  [96, 0, -13, 1.34, 1.24, 11, spring],
  [205, 0, -12, 1.16, 1.17, -6, spring],
  [320, 0, 2, .97, 1.05, 2, spring],
  [460, ...rest],
] };

const arrival = [0, -29, .94, 1.14, 0];
const settles = {
  crystal: [
    [0, ...arrival, fall], [96, 0, 6, 1.15, .79, -5],
    [113, 0, 5, 1.13, .82, -4, spring],
    [204, 0, -18, .91, 1.24, 9], [242, 0, -15, .96, 1.16, 5, fall],
    [352, 0, 2, 1.04, .96, -3, spring], [466, ...rest],
  ],
  coil: [
    [0, ...arrival, fall], [100, -3, 6, 1.15, .83, -24],
    [119, -3, 5, 1.12, .86, -22, spring],
    [213, 6, -7, .96, 1.13, 33], [310, -4, 1, .99, 1.03, -19, spring],
    [408, 3, 0, 1, 1, 9], [486, -1, 0, 1, 1, -3, spring], [550, ...rest],
  ],
  shell: [
    [0, ...arrival, fall], [104, 0, 8, 1.28, .72, -5],
    [143, 0, 6, 1.23, .78, -2, spring], [244, 0, -14, 1.02, 1.22, 3],
    [285, 0, -11, 1.01, 1.19, 2, fall], [401, 0, 3, 1.12, .90, -3, spring],
    [534, ...rest],
  ],
  capsule: [
    [0, ...arrival, fall], [99, 2, 7, 1.02, .88, 25],
    [122, 2, 5, .92, 1.04, 24, spring],
    [215, -4, -17, .97, 1.18, -28], [290, -1, -12, .98, 1.08, -17, fall],
    [394, 3, 4, 1.10, .88, 13, spring], [494, 0, -2, .98, 1.03, -4, spring],
    [556, ...rest],
  ],
  coral: [
    [0, ...arrival, fall], [102, -4, 6, 1.20, .80, -18],
    [118, -3, 5, 1.15, .85, -15, spring],
    [199, 4, -9, .91, 1.24, 17], [286, -5, -3, .97, 1.06, -12, spring],
    [370, 3, -1, 1.02, 1.06, 8], [471, -1, 0, 1, .99, -3, spring],
    [571, ...rest],
  ],
  energy: [
    [0, ...arrival, fall], [94, 0, 7, 1.22, .78, 0],
    [109, 0, 6, 1.16, .82, 0, spring],
    [190, 0, -12, 1.12, 1.23, 0, fall], [263, 0, 2, .98, .93, 0, spring],
    [365, 0, -6, 1.09, 1.13, 0, spring], [455, 0, 0, 1.03, 1.04, 0], [511, ...rest],
  ],
  beacon: [
    [0, ...arrival, fall], [110, 0, 7, 1.19, .82, 11],
    [131, 0, 6, 1.16, .86, 9, spring],
    [210, 0, -10, .97, 1.14, -12, fall], [305, 0, 5, 1.09, .91, 8, spring],
    [378, 0, -4, .98, 1.07, -4, fall], [458, 0, 2, 1.02, .98, 2, spring],
    [543, ...rest],
  ],
  wild: [
    [0, ...rest, spring], [100, 0, 0, 1.15, 1.17, -6],
    [202, 0, 0, .96, .96, 3, spring], [310, 0, 0, 1.07, 1.08, -1, spring],
    [431, ...rest],
  ],
};

const reelSeats = { crystal: 352, shell: 401, capsule: 394, beacon: 305 };

// The line trace triggers these shorter gestures at each symbol it reaches.
// Energy and beacons play theirs when they send power to the gun or gate.
const signals = {
  crystal: [
    [0, ...rest, spring], [108, 0, -17, .94, 1.19, -8, fall],
    [258, 0, 2, 1.08, .93, 3, spring], [380, ...rest],
  ],
  coil: [
    [0, ...rest, spring], [94, 4, -7, 1.06, 1.10, 26, spring],
    [194, -3, -2, .96, 1.03, -14, spring], [291, 1, 0, 1.02, 1, 6, spring],
    [410, ...rest],
  ],
  shell: [
    [0, ...rest, spring], [60, 0, 4, 1.16, .85, -5, spring],
    [171, 0, -10, 1.08, 1.15, 6, fall], [312, 0, 3, 1.08, .93, -2, spring],
    [455, ...rest],
  ],
  capsule: [
    [0, ...rest, spring], [61, -2, 2, 1.05, .96, -17, spring],
    [163, 3, -14, .98, 1.17, 19, fall], [283, -1, -4, 1.01, 1.02, -7, spring],
    [414, ...rest],
  ],
  coral: [
    [0, ...rest, spring], [100, -5, -6, .93, 1.17, -21, spring],
    [205, 4, -4, 1.04, 1.10, 14, spring], [315, -1, -2, 1, 1.025, -6, spring],
    [465, ...rest],
  ],
  energy: [
    [0, ...rest, spring], [72, 0, 1, .90, .88, 0, spring],
    [147, 0, -8, 1.21, 1.27, 0, spring], [249, 0, -2, 1.07, 1.09, 0, spring],
    [375, ...rest],
  ],
  beacon: [
    [0, ...rest, spring], [102, 0, -13, 1.07, 1.15, -9, spring],
    [192, 0, -9, 1.03, 1.10, 7, fall], [284, 0, 2, 1.07, .95, -3, spring],
    [405, ...rest],
  ],
  wild: [
    [0, ...rest, spring], [108, 0, -14, 1.17, 1.20, -4, fall],
    [220, 0, 4, 1.21, .84, 2, spring], [315, 0, -4, .98, 1.08, -1, spring],
    [460, ...rest],
  ],
};

export function symbolClips(art) {
  const clip = hits[art];
  return {
    hit: { ...clip, poses: [[0, ...rest], ...clip.poses] },
    settle: {
      poses: settles[art],
      contact: art === 'wild' ? undefined : settles[art][1][0],
      seat: reelSeats[art],
    },
    signal: { poses: signals[art] },
    ...(art === 'wild' ? { convert: conversion } : {}),
  };
}
