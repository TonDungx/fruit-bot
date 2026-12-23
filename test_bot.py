"""python test_bot.py"""
from bot import best_move, moves, push, resolve

# keo 1 qua vao cho trong -> day cot -> don
col = [(10, 0, 4, "cuke", False), (10, 4, 3, "dragon", False), (10, 7, 1, "kiwi", False)]
assert resolve(col)[:2] == ([], 1)
# qua bonus trong cot day -> xoa ca ban
assert resolve(col[:2] + [(10, 7, 1, "kiwi", True), (3, 0, 1, "mang", False)])[3]
# dong nuoc day sang phai
assert resolve([(1, 0, 1, "kiwi", False)])[0] == [(10, 0, 1, "kiwi", False)]
# tran ban
assert push([(1, 0, 1, "kiwi", False)] + [(c, 0, 1, "kiwi", False) for c in range(2, 11)], []) is None
# keo khong duoc nhay qua qua khac
blocked = [(10, 0, 1, "kiwi", False), (10, 1, 1, "mang", False)]
assert not any(m[0][3] == "kiwi" for m, _ in moves(blocked))
assert best_move(col[:2], []) is not None
print("OK")
# dua phep: qua 2 o thanh 2 kiwi
from bot import split
assert [p[2] for p in split([(10, 0, 2, "star", False)], 0)] == [1, 1]
# sap tran + het nuoc an toan -> van phai chon dua phep
from bot import wand_move
full = [(c, 0, 4, "cuke", False) for c in range(1, 11)] + [(c, 4, 3, "dragon", False) for c in range(1, 11)]
assert wand_move(full, []) is not None
