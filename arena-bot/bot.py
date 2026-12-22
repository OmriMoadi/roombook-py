"""A room-booking bot that uses the arena's public market and its own needs."""


from datetime import date, timedelta


def play(game, phase):
    if phase == "bids":
        bid_for_today(game)
    elif phase == "trading":
        accept_useful_offer(game)


def bid_for_today(game):
    market = game.see_market()
    rules = game.rules()
    status = game.my_status()
    today = market["round"] - 1
    remaining = [need for need in status["needs"] if need["day"] >= today]
    needs = sorted(
        (need for need in remaining if need["day"] == today),
        key=lambda need: (-need["value"], -need["minutes"]),
    )
    used = set()
    for need in needs[:2]:
        options = []
        for room in market["rooms"]:
            if not fits(need, room):
                continue
            available = set(room["free_30min_starts"])
            for start in sorted(available):
                slots = {add_minutes(start, offset) for offset in range(0, need["minutes"], 30)}
                if slots <= available and not any((room["room_id"], slot) in used for slot in slots):
                    options.append((room, start, slots))
        if not options:
            continue
        name_number = sum((i + 1) * ord(letter) for i, letter in enumerate(status["agent"]))
        target_slot = 16 + name_number % 4
        if rules["bid_visibility"] == "sealed":
            target_slot = 35 + name_number % 4
        room, start, slots = min(
            options,
            key=lambda option: (
                abs(int(option[1][:2]) * 2 + int(option[1][3:]) // 30 - target_slot),
                -option[0]["capacity"],
                option[0]["room_id"],
            ),
        )
        status = game.my_status()
        free = status["balance"] - status["open_bids_credits"]
        if free < 1:
            break
        budget_share = free * need["value"] // sum(item["value"] for item in remaining)
        if rules["bid_visibility"] == "sealed":
            target = need["value"] // 5
        elif rules["leftover_credit_value"] >= 1:
            target = need["value"] // 3
        else:
            target = need["value"] // 6
        credits = min(free, max(1, min(budget_share, target)))
        if game.place_bid(room["room_id"], start, add_minutes(start, need["minutes"]), credits).get("ok"):
            used.update((room["room_id"], slot) for slot in slots)
            remaining.remove(need)


def fits(need, room):
    return room["capacity"] >= need["group_size"] and (room["has_screen"] or not need["screen"])


def add_minutes(start, minutes):
    hour, minute = map(int, start.split(":"))
    total = hour * 60 + minute + minutes
    return f"{total // 60:02d}:{total % 60:02d}"


def accept_useful_offer(game):
    rules = game.rules()
    if rules["trades"] == "none":
        return
    market = game.see_market()
    status = game.my_status()
    rooms = {room["room_id"]: room for room in market["rooms"]}
    today = date.fromisoformat(market["date"])
    week_start = today - timedelta(days=market["round"] - 1)
    wins = {booking["booking_id"]: booking for booking in market["last_winning_bids"]}
    bookings = status["bookings"]
    covered = coverage_value(status["needs"], bookings, rooms, week_start, rules["length_rule"])
    best = None
    best_gain = 0
    for offer in status["open_offers_to_you"]:
        if offer["get"] or len(offer["give"]) != 1 or offer.get("promise"):
            continue
        booking = wins.get(offer["give"][0])
        if not booking or booking["agent"] != offer["from"]:
            continue
        day = booking["start"][:10]
        if day != today.isoformat() or sum(item["start"][:10] == day for item in bookings) >= 2:
            continue
        credits = offer["credits"]
        if credits > 0 or -credits > status["balance"] or (credits and rules["trades"] == "booking_only"):
            continue
        after = coverage_value(status["needs"], [*bookings, booking], rooms, week_start, rules["length_rule"])
        gain = after - covered + credits * rules["leftover_credit_value"]
        if gain > best_gain and after > covered:
            best, best_gain = offer["id"], gain
    if best is not None:
        game.accept_trade(best)


def coverage_value(needs, bookings, rooms, week_start, length_rule):
    """A booking contributes once, to the most valuable still-uncovered need it fits."""
    available = list(bookings)
    points = 0
    for need in sorted(needs, key=lambda item: (-item["value"], -item["minutes"])):
        day = (week_start + timedelta(days=need["day"])).isoformat()
        suitable = [
            booking for booking in available
            if booking["start"].startswith(day)
            and booking["room_id"] in rooms
            and fits(need, rooms[booking["room_id"]])
            and length_matches(booking, need["minutes"], length_rule)
        ]
        if suitable:
            available.remove(min(suitable, key=booking_minutes))
            points += need["value"]
    return points


def length_matches(booking, minutes, rule):
    duration = booking_minutes(booking)
    return duration == minutes if rule == "exact" else duration >= minutes


def booking_minutes(booking):
    start = booking["start"][11:16]
    end = booking["end"][11:16]
    return (int(end[:2]) - int(start[:2])) * 60 + int(end[3:]) - int(start[3:])
