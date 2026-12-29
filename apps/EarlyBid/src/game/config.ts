// Generated from math-sdk games/early_bid/library/configs/config_fe_early_bid.json
// Regenerate with design/sync_math_config.py after re-running the math.
export default {
	"providerName": "igs",
	"gameName": "early_bid",
	"gameID": "EarlyBid",
	"rtp": 0.9602,
	"numReels": 5,
	"numRows": [
		4,
		4,
		4,
		4,
		4
	],
	"betModes": {
		"base": {
			"cost": 1.0,
			"feature": true,
			"buyBonus": false,
			"rtp": 0.9602,
			"max_win": 25000.0
		},
		"warm": {
			"cost": 3.0,
			"feature": true,
			"buyBonus": false,
			"rtp": 0.9603,
			"max_win": 25000.0
		},
		"packed": {
			"cost": 6.0,
			"feature": true,
			"buyBonus": false,
			"rtp": 0.9604,
			"max_win": 25000.0
		},
		"reserve": {
			"cost": 100.0,
			"feature": false,
			"buyBonus": true,
			"rtp": 0.9605,
			"max_win": 25000.0
		},
		"glove": {
			"cost": 250.0,
			"feature": false,
			"buyBonus": true,
			"rtp": 0.9606,
			"max_win": 25000.0
		},
		"grandreserve": {
			"cost": 500.0,
			"feature": false,
			"buyBonus": true,
			"rtp": 0.9607,
			"max_win": 25000.0
		},
		"grandglove": {
			"cost": 1000.0,
			"feature": false,
			"buyBonus": true,
			"rtp": 0.9608,
			"max_win": 25000.0
		}
	},
	"paylines": {
		"0": [
			0,
			0,
			0,
			0,
			0
		],
		"1": [
			1,
			1,
			1,
			1,
			1
		],
		"2": [
			2,
			2,
			2,
			2,
			2
		],
		"3": [
			3,
			3,
			3,
			3,
			3
		],
		"4": [
			0,
			1,
			0,
			1,
			0
		],
		"5": [
			1,
			2,
			1,
			2,
			1
		],
		"6": [
			2,
			3,
			2,
			3,
			2
		],
		"7": [
			1,
			0,
			1,
			0,
			1
		],
		"8": [
			2,
			1,
			2,
			1,
			2
		],
		"9": [
			3,
			2,
			3,
			2,
			3
		],
		"10": [
			0,
			1,
			2,
			1,
			0
		],
		"11": [
			1,
			2,
			3,
			2,
			1
		],
		"12": [
			3,
			2,
			1,
			2,
			3
		],
		"13": [
			2,
			1,
			0,
			1,
			2
		],
		"14": [
			0,
			0,
			1,
			0,
			0
		],
		"15": [
			1,
			1,
			2,
			1,
			1
		],
		"16": [
			2,
			2,
			3,
			2,
			2
		],
		"17": [
			1,
			1,
			0,
			1,
			1
		],
		"18": [
			2,
			2,
			1,
			2,
			2
		],
		"19": [
			3,
			3,
			2,
			3,
			3
		]
	},
	"symbols": {
		"W": {
			"paytable": [
				{
					"5": 5
				}
			],
			"special_properties": [
				"wild"
			]
		},
		"P": {
			"paytable": null,
			"special_properties": [
				"paddle"
			]
		},
		"S": {
			"paytable": null,
			"special_properties": [
				"scatter"
			]
		},
		"H1": {
			"paytable": [
				{
					"3": 0.4
				},
				{
					"4": 1
				},
				{
					"5": 3
				}
			]
		},
		"H2": {
			"paytable": [
				{
					"3": 0.3
				},
				{
					"4": 0.8
				},
				{
					"5": 2
				}
			]
		},
		"H3": {
			"paytable": [
				{
					"3": 0.2
				},
				{
					"4": 0.6
				},
				{
					"5": 1.5
				}
			]
		},
		"H4": {
			"paytable": [
				{
					"3": 0.2
				},
				{
					"4": 0.5
				},
				{
					"5": 1.2
				}
			]
		},
		"H5": {
			"paytable": [
				{
					"3": 0.2
				},
				{
					"4": 0.4
				},
				{
					"5": 1
				}
			]
		},
		"L1": {
			"paytable": [
				{
					"3": 0.1
				},
				{
					"4": 0.2
				},
				{
					"5": 0.5
				}
			]
		},
		"L2": {
			"paytable": [
				{
					"3": 0.1
				},
				{
					"4": 0.2
				},
				{
					"5": 0.5
				}
			]
		},
		"L3": {
			"paytable": [
				{
					"3": 0.1
				},
				{
					"4": 0.2
				},
				{
					"5": 0.4
				}
			]
		},
		"L4": {
			"paytable": [
				{
					"3": 0.1
				},
				{
					"4": 0.2
				},
				{
					"5": 0.4
				}
			]
		}
	},
	"paddingReels": {
		"basegame": [
			[
				{
					"name": "P"
				},
				{
					"name": "L1"
				},
				{
					"name": "L4"
				},
				{
					"name": "H4"
				},
				{
					"name": "L4"
				},
				{
					"name": "L4"
				},
				{
					"name": "H1"
				},
				{
					"name": "H5"
				},
				{
					"name": "L1"
				},
				{
					"name": "H5"
				},
				{
					"name": "L2"
				},
				{
					"name": "H5"
				},
				{
					"name": "L1"
				},
				{
					"name": "L4"
				},
				{
					"name": "L1"
				},
				{
					"name": "P"
				},
				{
					"name": "H3"
				},
				{
					"name": "L1"
				},
				{
					"name": "H5"
				},
				{
					"name": "L2"
				},
				{
					"name": "S"
				},
				{
					"name": "H4"
				},
				{
					"name": "L3"
				},
				{
					"name": "L2"
				},
				{
					"name": "H1"
				},
				{
					"name": "L1"
				},
				{
					"name": "L4"
				},
				{
					"name": "H5"
				},
				{
					"name": "H3"
				},
				{
					"name": "L4"
				},
				{
					"name": "S"
				},
				{
					"name": "L4"
				},
				{
					"name": "H1"
				},
				{
					"name": "L1"
				},
				{
					"name": "H5"
				},
				{
					"name": "W"
				},
				{
					"name": "H4"
				},
				{
					"name": "L3"
				},
				{
					"name": "H4"
				},
				{
					"name": "L4"
				},
				{
					"name": "L1"
				},
				{
					"name": "H4"
				},
				{
					"name": "L4"
				},
				{
					"name": "L1"
				},
				{
					"name": "L1"
				},
				{
					"name": "H2"
				},
				{
					"name": "L1"
				},
				{
					"name": "H5"
				},
				{
					"name": "L2"
				},
				{
					"name": "H4"
				},
				{
					"name": "L3"
				},
				{
					"name": "H4"
				},
				{
					"name": "L2"
				},
				{
					"name": "L3"
				},
				{
					"name": "L1"
				},
				{
					"name": "L1"
				},
				{
					"name": "L3"
				},
				{
					"name": "L2"
				},
				{
					"name": "L1"
				},
				{
					"name": "L4"
				}
			],
			[
				{
					"name": "L4"
				},
				{
					"name": "L4"
				},
				{
					"name": "L4"
				},
				{
					"name": "L1"
				},
				{
					"name": "L1"
				},
				{
					"name": "H1"
				},
				{
					"name": "L3"
				},
				{
					"name": "L1"
				},
				{
					"name": "H5"
				},
				{
					"name": "H3"
				},
				{
					"name": "S"
				},
				{
					"name": "L4"
				},
				{
					"name": "L1"
				},
				{
					"name": "H2"
				},
				{
					"name": "H2"
				},
				{
					"name": "P"
				},
				{
					"name": "L4"
				},
				{
					"name": "L1"
				},
				{
					"name": "L4"
				},
				{
					"name": "H2"
				},
				{
					"name": "H3"
				},
				{
					"name": "L1"
				},
				{
					"name": "L4"
				},
				{
					"name": "L1"
				},
				{
					"name": "H4"
				},
				{
					"name": "W"
				},
				{
					"name": "L4"
				},
				{
					"name": "H5"
				},
				{
					"name": "L3"
				},
				{
					"name": "L3"
				},
				{
					"name": "L1"
				},
				{
					"name": "H5"
				},
				{
					"name": "L4"
				},
				{
					"name": "H4"
				},
				{
					"name": "H2"
				},
				{
					"name": "L2"
				},
				{
					"name": "H3"
				},
				{
					"name": "L2"
				},
				{
					"name": "H5"
				},
				{
					"name": "H5"
				},
				{
					"name": "L3"
				},
				{
					"name": "L4"
				},
				{
					"name": "H2"
				},
				{
					"name": "L4"
				},
				{
					"name": "L4"
				},
				{
					"name": "L3"
				},
				{
					"name": "L3"
				},
				{
					"name": "H1"
				},
				{
					"name": "H4"
				},
				{
					"name": "L2"
				},
				{
					"name": "P"
				},
				{
					"name": "H1"
				},
				{
					"name": "L2"
				},
				{
					"name": "H5"
				},
				{
					"name": "H1"
				},
				{
					"name": "S"
				},
				{
					"name": "L1"
				},
				{
					"name": "L1"
				},
				{
					"name": "H4"
				},
				{
					"name": "L3"
				}
			],
			[
				{
					"name": "L1"
				},
				{
					"name": "L2"
				},
				{
					"name": "L2"
				},
				{
					"name": "L2"
				},
				{
					"name": "H5"
				},
				{
					"name": "L2"
				},
				{
					"name": "L4"
				},
				{
					"name": "H1"
				},
				{
					"name": "L4"
				},
				{
					"name": "L4"
				},
				{
					"name": "W"
				},
				{
					"name": "L2"
				},
				{
					"name": "L4"
				},
				{
					"name": "L3"
				},
				{
					"name": "L3"
				},
				{
					"name": "L4"
				},
				{
					"name": "L1"
				},
				{
					"name": "H3"
				},
				{
					"name": "L3"
				},
				{
					"name": "L2"
				},
				{
					"name": "S"
				},
				{
					"name": "L3"
				},
				{
					"name": "H5"
				},
				{
					"name": "H5"
				},
				{
					"name": "L3"
				},
				{
					"name": "H2"
				},
				{
					"name": "L3"
				},
				{
					"name": "H2"
				},
				{
					"name": "L4"
				},
				{
					"name": "H5"
				},
				{
					"name": "S"
				},
				{
					"name": "L4"
				},
				{
					"name": "L2"
				},
				{
					"name": "H4"
				},
				{
					"name": "L2"
				},
				{
					"name": "P"
				},
				{
					"name": "H5"
				},
				{
					"name": "L4"
				},
				{
					"name": "L3"
				},
				{
					"name": "H3"
				},
				{
					"name": "P"
				},
				{
					"name": "L3"
				},
				{
					"name": "H5"
				},
				{
					"name": "L1"
				},
				{
					"name": "L4"
				},
				{
					"name": "L4"
				},
				{
					"name": "L3"
				},
				{
					"name": "L4"
				},
				{
					"name": "H2"
				},
				{
					"name": "L3"
				},
				{
					"name": "L4"
				},
				{
					"name": "L4"
				},
				{
					"name": "H2"
				},
				{
					"name": "L3"
				},
				{
					"name": "L3"
				},
				{
					"name": "L4"
				},
				{
					"name": "L3"
				},
				{
					"name": "L1"
				},
				{
					"name": "H2"
				},
				{
					"name": "L4"
				}
			],
			[
				{
					"name": "L4"
				},
				{
					"name": "L3"
				},
				{
					"name": "H1"
				},
				{
					"name": "H3"
				},
				{
					"name": "H3"
				},
				{
					"name": "L2"
				},
				{
					"name": "L3"
				},
				{
					"name": "L2"
				},
				{
					"name": "L1"
				},
				{
					"name": "L4"
				},
				{
					"name": "L4"
				},
				{
					"name": "L1"
				},
				{
					"name": "H3"
				},
				{
					"name": "L3"
				},
				{
					"name": "L3"
				},
				{
					"name": "S"
				},
				{
					"name": "L2"
				},
				{
					"name": "L4"
				},
				{
					"name": "L2"
				},
				{
					"name": "L4"
				},
				{
					"name": "P"
				},
				{
					"name": "H2"
				},
				{
					"name": "L2"
				},
				{
					"name": "L3"
				},
				{
					"name": "H5"
				},
				{
					"name": "L3"
				},
				{
					"name": "L1"
				},
				{
					"name": "H4"
				},
				{
					"name": "H5"
				},
				{
					"name": "H4"
				},
				{
					"name": "W"
				},
				{
					"name": "H2"
				},
				{
					"name": "L1"
				},
				{
					"name": "L4"
				},
				{
					"name": "L1"
				},
				{
					"name": "L2"
				},
				{
					"name": "H4"
				},
				{
					"name": "L3"
				},
				{
					"name": "L4"
				},
				{
					"name": "L4"
				},
				{
					"name": "L2"
				},
				{
					"name": "L3"
				},
				{
					"name": "L4"
				},
				{
					"name": "L4"
				},
				{
					"name": "L2"
				},
				{
					"name": "S"
				},
				{
					"name": "L4"
				},
				{
					"name": "L4"
				},
				{
					"name": "L4"
				},
				{
					"name": "H1"
				},
				{
					"name": "P"
				},
				{
					"name": "H5"
				},
				{
					"name": "H1"
				},
				{
					"name": "L2"
				},
				{
					"name": "H3"
				},
				{
					"name": "H5"
				},
				{
					"name": "L1"
				},
				{
					"name": "H3"
				},
				{
					"name": "L3"
				},
				{
					"name": "H5"
				}
			],
			[
				{
					"name": "H2"
				},
				{
					"name": "H4"
				},
				{
					"name": "L3"
				},
				{
					"name": "L3"
				},
				{
					"name": "L3"
				},
				{
					"name": "H1"
				},
				{
					"name": "L4"
				},
				{
					"name": "H3"
				},
				{
					"name": "H5"
				},
				{
					"name": "L1"
				},
				{
					"name": "P"
				},
				{
					"name": "H4"
				},
				{
					"name": "H4"
				},
				{
					"name": "H1"
				},
				{
					"name": "L2"
				},
				{
					"name": "P"
				},
				{
					"name": "L3"
				},
				{
					"name": "L4"
				},
				{
					"name": "L1"
				},
				{
					"name": "L3"
				},
				{
					"name": "L4"
				},
				{
					"name": "L2"
				},
				{
					"name": "L1"
				},
				{
					"name": "H5"
				},
				{
					"name": "H1"
				},
				{
					"name": "H2"
				},
				{
					"name": "L4"
				},
				{
					"name": "L4"
				},
				{
					"name": "L4"
				},
				{
					"name": "L4"
				},
				{
					"name": "S"
				},
				{
					"name": "L2"
				},
				{
					"name": "L3"
				},
				{
					"name": "H2"
				},
				{
					"name": "H2"
				},
				{
					"name": "S"
				},
				{
					"name": "L4"
				},
				{
					"name": "L4"
				},
				{
					"name": "H2"
				},
				{
					"name": "H2"
				},
				{
					"name": "W"
				},
				{
					"name": "L2"
				},
				{
					"name": "H4"
				},
				{
					"name": "H2"
				},
				{
					"name": "L3"
				},
				{
					"name": "L2"
				},
				{
					"name": "L3"
				},
				{
					"name": "H4"
				},
				{
					"name": "L2"
				},
				{
					"name": "L2"
				},
				{
					"name": "H3"
				},
				{
					"name": "H3"
				},
				{
					"name": "H4"
				},
				{
					"name": "H5"
				},
				{
					"name": "L1"
				},
				{
					"name": "L1"
				},
				{
					"name": "L1"
				},
				{
					"name": "L4"
				},
				{
					"name": "L4"
				},
				{
					"name": "L1"
				}
			]
		],
		"freegame": [
			[
				{
					"name": "S"
				},
				{
					"name": "H5"
				},
				{
					"name": "H3"
				},
				{
					"name": "L4"
				},
				{
					"name": "L3"
				},
				{
					"name": "H5"
				},
				{
					"name": "H3"
				},
				{
					"name": "H3"
				},
				{
					"name": "H5"
				},
				{
					"name": "L1"
				},
				{
					"name": "H3"
				},
				{
					"name": "H5"
				},
				{
					"name": "H3"
				},
				{
					"name": "L4"
				},
				{
					"name": "L4"
				},
				{
					"name": "H3"
				},
				{
					"name": "L4"
				},
				{
					"name": "H5"
				},
				{
					"name": "H5"
				},
				{
					"name": "L1"
				},
				{
					"name": "L1"
				},
				{
					"name": "L4"
				},
				{
					"name": "L3"
				},
				{
					"name": "L2"
				},
				{
					"name": "H3"
				},
				{
					"name": "P"
				},
				{
					"name": "H2"
				},
				{
					"name": "H5"
				},
				{
					"name": "H1"
				},
				{
					"name": "L2"
				},
				{
					"name": "L3"
				},
				{
					"name": "H4"
				},
				{
					"name": "H3"
				},
				{
					"name": "L1"
				},
				{
					"name": "H3"
				},
				{
					"name": "P"
				},
				{
					"name": "L3"
				},
				{
					"name": "L2"
				},
				{
					"name": "H1"
				},
				{
					"name": "L3"
				},
				{
					"name": "P"
				},
				{
					"name": "L2"
				},
				{
					"name": "L2"
				},
				{
					"name": "H3"
				},
				{
					"name": "L3"
				},
				{
					"name": "P"
				},
				{
					"name": "H5"
				},
				{
					"name": "L4"
				},
				{
					"name": "L3"
				},
				{
					"name": "H1"
				},
				{
					"name": "W"
				},
				{
					"name": "H5"
				},
				{
					"name": "H5"
				},
				{
					"name": "L4"
				},
				{
					"name": "L1"
				},
				{
					"name": "L4"
				},
				{
					"name": "L4"
				},
				{
					"name": "H3"
				},
				{
					"name": "H5"
				},
				{
					"name": "L2"
				}
			],
			[
				{
					"name": "H3"
				},
				{
					"name": "H4"
				},
				{
					"name": "L3"
				},
				{
					"name": "H5"
				},
				{
					"name": "H4"
				},
				{
					"name": "W"
				},
				{
					"name": "L2"
				},
				{
					"name": "L4"
				},
				{
					"name": "L2"
				},
				{
					"name": "L2"
				},
				{
					"name": "P"
				},
				{
					"name": "H5"
				},
				{
					"name": "L2"
				},
				{
					"name": "H4"
				},
				{
					"name": "H4"
				},
				{
					"name": "P"
				},
				{
					"name": "H5"
				},
				{
					"name": "L1"
				},
				{
					"name": "H1"
				},
				{
					"name": "L1"
				},
				{
					"name": "P"
				},
				{
					"name": "L1"
				},
				{
					"name": "L2"
				},
				{
					"name": "H4"
				},
				{
					"name": "L1"
				},
				{
					"name": "L1"
				},
				{
					"name": "L3"
				},
				{
					"name": "L3"
				},
				{
					"name": "H4"
				},
				{
					"name": "L2"
				},
				{
					"name": "L2"
				},
				{
					"name": "L1"
				},
				{
					"name": "L1"
				},
				{
					"name": "H2"
				},
				{
					"name": "H5"
				},
				{
					"name": "S"
				},
				{
					"name": "L3"
				},
				{
					"name": "L1"
				},
				{
					"name": "L4"
				},
				{
					"name": "L4"
				},
				{
					"name": "P"
				},
				{
					"name": "H1"
				},
				{
					"name": "L1"
				},
				{
					"name": "L1"
				},
				{
					"name": "H4"
				},
				{
					"name": "L4"
				},
				{
					"name": "H5"
				},
				{
					"name": "H5"
				},
				{
					"name": "L3"
				},
				{
					"name": "L3"
				},
				{
					"name": "L1"
				},
				{
					"name": "L4"
				},
				{
					"name": "H2"
				},
				{
					"name": "L3"
				},
				{
					"name": "L3"
				},
				{
					"name": "L1"
				},
				{
					"name": "H3"
				},
				{
					"name": "H5"
				},
				{
					"name": "H3"
				},
				{
					"name": "L2"
				}
			],
			[
				{
					"name": "W"
				},
				{
					"name": "H5"
				},
				{
					"name": "L3"
				},
				{
					"name": "H2"
				},
				{
					"name": "H3"
				},
				{
					"name": "L4"
				},
				{
					"name": "H5"
				},
				{
					"name": "L2"
				},
				{
					"name": "L2"
				},
				{
					"name": "H4"
				},
				{
					"name": "H1"
				},
				{
					"name": "H4"
				},
				{
					"name": "H4"
				},
				{
					"name": "L1"
				},
				{
					"name": "L4"
				},
				{
					"name": "L3"
				},
				{
					"name": "L1"
				},
				{
					"name": "H1"
				},
				{
					"name": "H3"
				},
				{
					"name": "H2"
				},
				{
					"name": "P"
				},
				{
					"name": "L2"
				},
				{
					"name": "H5"
				},
				{
					"name": "L3"
				},
				{
					"name": "L1"
				},
				{
					"name": "S"
				},
				{
					"name": "L4"
				},
				{
					"name": "H3"
				},
				{
					"name": "L1"
				},
				{
					"name": "H5"
				},
				{
					"name": "P"
				},
				{
					"name": "L2"
				},
				{
					"name": "L4"
				},
				{
					"name": "H5"
				},
				{
					"name": "H1"
				},
				{
					"name": "P"
				},
				{
					"name": "L4"
				},
				{
					"name": "H4"
				},
				{
					"name": "H2"
				},
				{
					"name": "H3"
				},
				{
					"name": "H5"
				},
				{
					"name": "L4"
				},
				{
					"name": "L4"
				},
				{
					"name": "L4"
				},
				{
					"name": "L4"
				},
				{
					"name": "L3"
				},
				{
					"name": "L3"
				},
				{
					"name": "H1"
				},
				{
					"name": "H3"
				},
				{
					"name": "L1"
				},
				{
					"name": "H3"
				},
				{
					"name": "H5"
				},
				{
					"name": "H3"
				},
				{
					"name": "L1"
				},
				{
					"name": "L3"
				},
				{
					"name": "P"
				},
				{
					"name": "L2"
				},
				{
					"name": "L2"
				},
				{
					"name": "H5"
				},
				{
					"name": "L2"
				}
			],
			[
				{
					"name": "P"
				},
				{
					"name": "L1"
				},
				{
					"name": "H5"
				},
				{
					"name": "L1"
				},
				{
					"name": "L2"
				},
				{
					"name": "L1"
				},
				{
					"name": "H4"
				},
				{
					"name": "L2"
				},
				{
					"name": "H1"
				},
				{
					"name": "L1"
				},
				{
					"name": "L3"
				},
				{
					"name": "H1"
				},
				{
					"name": "H4"
				},
				{
					"name": "H5"
				},
				{
					"name": "H2"
				},
				{
					"name": "H5"
				},
				{
					"name": "L1"
				},
				{
					"name": "L1"
				},
				{
					"name": "H3"
				},
				{
					"name": "L4"
				},
				{
					"name": "P"
				},
				{
					"name": "L2"
				},
				{
					"name": "L3"
				},
				{
					"name": "H5"
				},
				{
					"name": "H5"
				},
				{
					"name": "P"
				},
				{
					"name": "L3"
				},
				{
					"name": "H2"
				},
				{
					"name": "L1"
				},
				{
					"name": "L3"
				},
				{
					"name": "H5"
				},
				{
					"name": "L2"
				},
				{
					"name": "L2"
				},
				{
					"name": "L3"
				},
				{
					"name": "H3"
				},
				{
					"name": "L2"
				},
				{
					"name": "L4"
				},
				{
					"name": "L3"
				},
				{
					"name": "L3"
				},
				{
					"name": "H5"
				},
				{
					"name": "W"
				},
				{
					"name": "L2"
				},
				{
					"name": "H5"
				},
				{
					"name": "H2"
				},
				{
					"name": "L2"
				},
				{
					"name": "S"
				},
				{
					"name": "L3"
				},
				{
					"name": "H4"
				},
				{
					"name": "H4"
				},
				{
					"name": "H3"
				},
				{
					"name": "P"
				},
				{
					"name": "L4"
				},
				{
					"name": "L4"
				},
				{
					"name": "L2"
				},
				{
					"name": "L1"
				},
				{
					"name": "L4"
				},
				{
					"name": "H5"
				},
				{
					"name": "L4"
				},
				{
					"name": "H3"
				},
				{
					"name": "L3"
				}
			],
			[
				{
					"name": "L1"
				},
				{
					"name": "L1"
				},
				{
					"name": "L2"
				},
				{
					"name": "L4"
				},
				{
					"name": "L2"
				},
				{
					"name": "L3"
				},
				{
					"name": "L4"
				},
				{
					"name": "H2"
				},
				{
					"name": "L2"
				},
				{
					"name": "L4"
				},
				{
					"name": "P"
				},
				{
					"name": "L1"
				},
				{
					"name": "L2"
				},
				{
					"name": "H4"
				},
				{
					"name": "H2"
				},
				{
					"name": "P"
				},
				{
					"name": "H4"
				},
				{
					"name": "H2"
				},
				{
					"name": "L1"
				},
				{
					"name": "L1"
				},
				{
					"name": "H5"
				},
				{
					"name": "H2"
				},
				{
					"name": "L1"
				},
				{
					"name": "L4"
				},
				{
					"name": "H3"
				},
				{
					"name": "W"
				},
				{
					"name": "L2"
				},
				{
					"name": "L1"
				},
				{
					"name": "L2"
				},
				{
					"name": "H1"
				},
				{
					"name": "S"
				},
				{
					"name": "L2"
				},
				{
					"name": "L3"
				},
				{
					"name": "H5"
				},
				{
					"name": "H4"
				},
				{
					"name": "H1"
				},
				{
					"name": "L4"
				},
				{
					"name": "L2"
				},
				{
					"name": "L3"
				},
				{
					"name": "L2"
				},
				{
					"name": "P"
				},
				{
					"name": "H4"
				},
				{
					"name": "L4"
				},
				{
					"name": "L1"
				},
				{
					"name": "H3"
				},
				{
					"name": "P"
				},
				{
					"name": "H4"
				},
				{
					"name": "L1"
				},
				{
					"name": "H1"
				},
				{
					"name": "H3"
				},
				{
					"name": "L1"
				},
				{
					"name": "L2"
				},
				{
					"name": "L2"
				},
				{
					"name": "L1"
				},
				{
					"name": "H3"
				},
				{
					"name": "L3"
				},
				{
					"name": "H3"
				},
				{
					"name": "L3"
				},
				{
					"name": "H2"
				},
				{
					"name": "H2"
				}
			]
		],
		"sale": [
			[
				{
					"name": "H2"
				},
				{
					"name": "H3"
				},
				{
					"name": "H5"
				},
				{
					"name": "H5"
				},
				{
					"name": "H3"
				},
				{
					"name": "P"
				},
				{
					"name": "H4"
				},
				{
					"name": "H1"
				},
				{
					"name": "H3"
				},
				{
					"name": "H5"
				},
				{
					"name": "P"
				},
				{
					"name": "H2"
				},
				{
					"name": "H1"
				},
				{
					"name": "H1"
				},
				{
					"name": "H1"
				},
				{
					"name": "P"
				},
				{
					"name": "H4"
				},
				{
					"name": "H4"
				},
				{
					"name": "H4"
				},
				{
					"name": "H4"
				},
				{
					"name": "H3"
				},
				{
					"name": "H3"
				},
				{
					"name": "H3"
				},
				{
					"name": "H1"
				},
				{
					"name": "H5"
				},
				{
					"name": "H5"
				},
				{
					"name": "H4"
				},
				{
					"name": "H5"
				},
				{
					"name": "H2"
				},
				{
					"name": "H5"
				},
				{
					"name": "H1"
				},
				{
					"name": "H3"
				},
				{
					"name": "H2"
				},
				{
					"name": "H5"
				},
				{
					"name": "H5"
				},
				{
					"name": "H4"
				},
				{
					"name": "H2"
				},
				{
					"name": "H1"
				},
				{
					"name": "H1"
				},
				{
					"name": "H5"
				},
				{
					"name": "H5"
				},
				{
					"name": "H4"
				},
				{
					"name": "H5"
				},
				{
					"name": "H2"
				},
				{
					"name": "H4"
				},
				{
					"name": "H4"
				},
				{
					"name": "H5"
				},
				{
					"name": "H2"
				},
				{
					"name": "H4"
				},
				{
					"name": "H1"
				},
				{
					"name": "W"
				},
				{
					"name": "H2"
				},
				{
					"name": "H5"
				},
				{
					"name": "H4"
				},
				{
					"name": "H1"
				},
				{
					"name": "H2"
				},
				{
					"name": "H3"
				},
				{
					"name": "H4"
				},
				{
					"name": "H3"
				},
				{
					"name": "H1"
				}
			],
			[
				{
					"name": "H4"
				},
				{
					"name": "H5"
				},
				{
					"name": "H2"
				},
				{
					"name": "H2"
				},
				{
					"name": "H5"
				},
				{
					"name": "H2"
				},
				{
					"name": "H3"
				},
				{
					"name": "H1"
				},
				{
					"name": "H4"
				},
				{
					"name": "H4"
				},
				{
					"name": "H2"
				},
				{
					"name": "H3"
				},
				{
					"name": "H1"
				},
				{
					"name": "H2"
				},
				{
					"name": "H1"
				},
				{
					"name": "H5"
				},
				{
					"name": "H4"
				},
				{
					"name": "H4"
				},
				{
					"name": "H5"
				},
				{
					"name": "H4"
				},
				{
					"name": "H4"
				},
				{
					"name": "H5"
				},
				{
					"name": "H5"
				},
				{
					"name": "H4"
				},
				{
					"name": "H2"
				},
				{
					"name": "W"
				},
				{
					"name": "H3"
				},
				{
					"name": "H2"
				},
				{
					"name": "H3"
				},
				{
					"name": "H2"
				},
				{
					"name": "H5"
				},
				{
					"name": "H2"
				},
				{
					"name": "H2"
				},
				{
					"name": "H4"
				},
				{
					"name": "H3"
				},
				{
					"name": "H3"
				},
				{
					"name": "H4"
				},
				{
					"name": "H5"
				},
				{
					"name": "H2"
				},
				{
					"name": "H1"
				},
				{
					"name": "P"
				},
				{
					"name": "H5"
				},
				{
					"name": "H2"
				},
				{
					"name": "H5"
				},
				{
					"name": "H1"
				},
				{
					"name": "P"
				},
				{
					"name": "H5"
				},
				{
					"name": "H2"
				},
				{
					"name": "H3"
				},
				{
					"name": "H2"
				},
				{
					"name": "P"
				},
				{
					"name": "H4"
				},
				{
					"name": "H2"
				},
				{
					"name": "H5"
				},
				{
					"name": "H4"
				},
				{
					"name": "H5"
				},
				{
					"name": "H4"
				},
				{
					"name": "H5"
				},
				{
					"name": "H5"
				},
				{
					"name": "H4"
				}
			],
			[
				{
					"name": "H5"
				},
				{
					"name": "H5"
				},
				{
					"name": "H4"
				},
				{
					"name": "H3"
				},
				{
					"name": "H5"
				},
				{
					"name": "H2"
				},
				{
					"name": "H4"
				},
				{
					"name": "H2"
				},
				{
					"name": "H1"
				},
				{
					"name": "H3"
				},
				{
					"name": "P"
				},
				{
					"name": "H5"
				},
				{
					"name": "H3"
				},
				{
					"name": "H3"
				},
				{
					"name": "H5"
				},
				{
					"name": "P"
				},
				{
					"name": "H2"
				},
				{
					"name": "H3"
				},
				{
					"name": "H5"
				},
				{
					"name": "H3"
				},
				{
					"name": "W"
				},
				{
					"name": "H5"
				},
				{
					"name": "H5"
				},
				{
					"name": "H1"
				},
				{
					"name": "H5"
				},
				{
					"name": "H4"
				},
				{
					"name": "H1"
				},
				{
					"name": "H5"
				},
				{
					"name": "H5"
				},
				{
					"name": "H4"
				},
				{
					"name": "H5"
				},
				{
					"name": "H4"
				},
				{
					"name": "H5"
				},
				{
					"name": "H5"
				},
				{
					"name": "H3"
				},
				{
					"name": "H4"
				},
				{
					"name": "H4"
				},
				{
					"name": "H3"
				},
				{
					"name": "H4"
				},
				{
					"name": "H4"
				},
				{
					"name": "H4"
				},
				{
					"name": "H5"
				},
				{
					"name": "H1"
				},
				{
					"name": "H5"
				},
				{
					"name": "H3"
				},
				{
					"name": "H3"
				},
				{
					"name": "H2"
				},
				{
					"name": "H2"
				},
				{
					"name": "H3"
				},
				{
					"name": "H4"
				},
				{
					"name": "H5"
				},
				{
					"name": "H5"
				},
				{
					"name": "H2"
				},
				{
					"name": "H4"
				},
				{
					"name": "H1"
				},
				{
					"name": "P"
				},
				{
					"name": "H4"
				},
				{
					"name": "H5"
				},
				{
					"name": "H3"
				},
				{
					"name": "H4"
				}
			],
			[
				{
					"name": "P"
				},
				{
					"name": "H2"
				},
				{
					"name": "H3"
				},
				{
					"name": "H4"
				},
				{
					"name": "H5"
				},
				{
					"name": "H2"
				},
				{
					"name": "H3"
				},
				{
					"name": "H1"
				},
				{
					"name": "H2"
				},
				{
					"name": "H3"
				},
				{
					"name": "P"
				},
				{
					"name": "H2"
				},
				{
					"name": "H3"
				},
				{
					"name": "H5"
				},
				{
					"name": "H3"
				},
				{
					"name": "H1"
				},
				{
					"name": "H3"
				},
				{
					"name": "H3"
				},
				{
					"name": "H2"
				},
				{
					"name": "H1"
				},
				{
					"name": "W"
				},
				{
					"name": "H5"
				},
				{
					"name": "H5"
				},
				{
					"name": "H1"
				},
				{
					"name": "H3"
				},
				{
					"name": "H2"
				},
				{
					"name": "H5"
				},
				{
					"name": "H3"
				},
				{
					"name": "H5"
				},
				{
					"name": "H3"
				},
				{
					"name": "H2"
				},
				{
					"name": "H3"
				},
				{
					"name": "H3"
				},
				{
					"name": "H5"
				},
				{
					"name": "H2"
				},
				{
					"name": "H3"
				},
				{
					"name": "H5"
				},
				{
					"name": "H2"
				},
				{
					"name": "H2"
				},
				{
					"name": "H1"
				},
				{
					"name": "H4"
				},
				{
					"name": "H4"
				},
				{
					"name": "H2"
				},
				{
					"name": "H2"
				},
				{
					"name": "H2"
				},
				{
					"name": "P"
				},
				{
					"name": "H4"
				},
				{
					"name": "H4"
				},
				{
					"name": "H5"
				},
				{
					"name": "H2"
				},
				{
					"name": "H3"
				},
				{
					"name": "H5"
				},
				{
					"name": "H2"
				},
				{
					"name": "H5"
				},
				{
					"name": "H1"
				},
				{
					"name": "H3"
				},
				{
					"name": "H5"
				},
				{
					"name": "H4"
				},
				{
					"name": "H1"
				},
				{
					"name": "H1"
				}
			],
			[
				{
					"name": "H5"
				},
				{
					"name": "H4"
				},
				{
					"name": "H5"
				},
				{
					"name": "H4"
				},
				{
					"name": "H5"
				},
				{
					"name": "H5"
				},
				{
					"name": "H5"
				},
				{
					"name": "H3"
				},
				{
					"name": "H4"
				},
				{
					"name": "H3"
				},
				{
					"name": "H3"
				},
				{
					"name": "H2"
				},
				{
					"name": "H2"
				},
				{
					"name": "H4"
				},
				{
					"name": "H5"
				},
				{
					"name": "H3"
				},
				{
					"name": "H5"
				},
				{
					"name": "H5"
				},
				{
					"name": "H3"
				},
				{
					"name": "H4"
				},
				{
					"name": "H1"
				},
				{
					"name": "H3"
				},
				{
					"name": "H5"
				},
				{
					"name": "H2"
				},
				{
					"name": "H3"
				},
				{
					"name": "H1"
				},
				{
					"name": "H4"
				},
				{
					"name": "H1"
				},
				{
					"name": "H4"
				},
				{
					"name": "H1"
				},
				{
					"name": "P"
				},
				{
					"name": "H3"
				},
				{
					"name": "H4"
				},
				{
					"name": "H5"
				},
				{
					"name": "H3"
				},
				{
					"name": "H5"
				},
				{
					"name": "H5"
				},
				{
					"name": "H4"
				},
				{
					"name": "H5"
				},
				{
					"name": "H5"
				},
				{
					"name": "P"
				},
				{
					"name": "H5"
				},
				{
					"name": "H3"
				},
				{
					"name": "H2"
				},
				{
					"name": "H2"
				},
				{
					"name": "P"
				},
				{
					"name": "H2"
				},
				{
					"name": "H5"
				},
				{
					"name": "H3"
				},
				{
					"name": "H3"
				},
				{
					"name": "W"
				},
				{
					"name": "H2"
				},
				{
					"name": "H1"
				},
				{
					"name": "H1"
				},
				{
					"name": "H5"
				},
				{
					"name": "H5"
				},
				{
					"name": "H1"
				},
				{
					"name": "H1"
				},
				{
					"name": "H5"
				},
				{
					"name": "H5"
				}
			]
		]
	},
	"feature": {
		"reserveSpins": 10,
		"reserveTarget": 5,
		"retrigger": {
			"2": 2,
			"3": 4,
			"4": 4,
			"5": 4
		},
		"reserveStart": {
			"natural": 1,
			"reserve": 2,
			"grandreserve": 3
		},
		"saleTarget": 20,
		"saleOpen": 2,
		"saleStart": {
			"natural": 1,
			"glove": 1,
			"grandglove": 4
		},
		"saleMaxSteps": 60,
		"scattersReserve": 3,
		"scattersSale": 4,
		"digitMin": 1,
		"digitMax": 9,
		"wincap": 25000
	}
} as const;
