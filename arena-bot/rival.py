"""A low-spend comparison bot for the local head-to-head challenge."""


def play(game, phase):
    if phase != "bids":
        return
    market = game.see_market()
    status = game.my_status()
    today = market["round"] - 1
    starts_used = set()
    assigned = 0
    for need in sorted(status["needs"], key=lambda need: -need["value"]):
        if need["day"] != today or assigned >= min(2, status["balance"]):
            continue
        options = []
        for room in market["rooms"]:
            if room["capacity"] < need["group_size"] or (need["screen"] and not room["has_screen"]):
                continue
            free = {int(s[:2]) * 60 + int(s[-2:]) for s in room["free_30min_starts"]}
            for start in free:
                slots = set(range(start, start + need["minutes"], 30))
                if slots <= free and not slots & starts_used:
                    options.append((abs(start - 10 * 60), room["room_id"], start, slots))
        if options:
            _, room_id, start, slots = min(options)
            end = start + need["minutes"]
            if game.place_bid(room_id, f"{start // 60:02d}:{start % 60:02d}",
                              f"{end // 60:02d}:{end % 60:02d}", 1).get("ok"):
                assigned += 1
                starts_used.update(slots)
