SUITS = ["C", "H", "D", "S"]
CARD_VALUES = ["A", "K", "Q", "J", "T", "N"]

LEFT_SUIT_INDEX = {
    "C" : "S",
    "H" : "D",
    "D" : "H",
    "S" : "C"
}

RANK_ORDER = {"N": 1, "T": 2, "J": 3, "Q": 4, "K": 5, "A": 6}

BIDDING_ACTIONS = set(["PASS", "PICK", "C", "H", "D", "S", "ALONE", "ALONE_C", "ALONE_H", "ALONE_D", "ALONE_S"])

CARD_TO_IDX = {
    "CA" : 0,
    "CK" : 1,
    "CQ" : 2,
    "CJ" : 3,
    "CT" : 4,
    "CN" : 5,
    "HA" : 6,
    "HK" : 7,
    "HQ" : 8,
    "HJ" : 9,
    "HT" : 10,
    "HN" : 11,
    "DA" : 12,
    "DK" : 13,
    "DQ" : 14,
    "DJ" : 15,
    "DT" : 16,
    "DN" : 17,
    "SA" : 18,
    "SK" : 19,
    "SQ" : 20,
    "SJ" : 21,
    "ST" : 22,
    "SN" : 23
}
IDX_TO_CARD = {
    0 : "CA",
    1 : "CK",
    2 : "CQ",
    3 : "CJ",
    4 : "CT",
    5 : "CN",
    6 : "HA",
    7 : "HK",
    8 : "HQ",
    9 : "HJ",
    10 : "HT",
    11 : "HN",
    12 : "DA",
    13 : "DK",
    14 : "DQ",
    15 : "DJ",
    16 : "DT",
    17 : "DN",
    18 : "SA",
    19 : "SK",
    20 : "SQ",
    21 : "SJ",
    22 : "ST",
    23 : "SN"
}
