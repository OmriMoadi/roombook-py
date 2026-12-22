# Decisions

Your words, not Claude's. One or two sentences each. In class you explain them without the screen.

## Step 1

### Before you write code: how will your bot choose the room, the hour and the price?

Assistant draft for review: pick a room with enough seats and a required screen, find an entirely free window, and reserve credits for remaining needs.


### Your prediction: which of your three rules will fail first, and why?

Working hypothesis: always choosing the same popular start would fail first because other bidders could repeatedly collide with it.


### What failed in practice, and what did you change because of it?

The starter obtained zero bookings. The implementation now searches for a full window and splits the budget across current and remaining needs.


### Which bugs did you find in the code you got? For each one: what did you see in the match, and what was the cause?

Code inspection found two starter defects: a room with exactly the needed capacity was rejected, and the free-window check skipped the last half-hour.


### Score before and after that change (from the check)

The starter averaged 25 total points. The first working version averaged 113 total points and finished first in 26 of 40 matches.


### One thing Claude suggested and you did not accept, and why

Rejected design alternative for review: bidding the full value of every need spends credits that might buy another booking later.


### The three hidden tasks: what do you think they are, and what did you do about them?

Three hypotheses for review: the value of leftover credits can change, competitors can prefer different hours, and published winners can reveal our past starts. The bot reads the current credit rule and searches the public availability each round.

## Step 2

### Which step 1 decision stopped working against the crowd, and why?

Against a stronger crowd, early bidding can still collide. The initial working bot dropped from 88.5 need points against the original bots to 86.9 against the stronger crowd after trading was added; those figures are from different runs and measure different opponent pools.


### When does your bot accept an offer? Write it as a rule, without code.

Accept a documented, affordable offer for a room that adds coverage, stays within the daily limit, and gains more points than its credit cost.


### One criterion in your strategy.md that Claude understood differently from you. What did you change?

Criterion to discuss: an affordable room was initially too broad. A room must add new coverage after evaluating existing bookings and current capacity, screen and length rules.


### The three hidden tasks: what do you think they are, and what did you do about them?

Three unconfirmed hypotheses for review: offers may request a booking in return, may bundle bookings, or may include a promise. The current strategy declines those cases without taking action.

### Challenge observations

The comparison bot won 15 of 30 duels by spending one credit and prioritizing high-value needs. The main bot preserves more credits in ordinary weeks and uses a different start window under sealed bidding. In the sealed-bid scenario, the earlier version won 0 of 30; the revised version won 24 of 30.

## Step 3

### Which fault did your first tests miss, and why?

### One comment you got in the review, and what you did with it

### What in your bot would you not trust in the tournament?

### The three hidden tasks: what do you think they are, and what did you do about them?
