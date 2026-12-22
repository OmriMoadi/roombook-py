# Arena trade strategy

The bot evaluates binding offer fields and visible booking data. It prioritizes covering needs while preserving credits for later days.

- Given an accessible offer for a room that covers an unmet need, when the additional points exceed the cost in credits and the daily booking limit is respected, then accept it.
- Given a room that is too small, lacks a required screen, or fails the current match's length rule, when the room is offered, then do not count it as covering the need.
- Given a booking that already covers the need, when a second booking is offered, then decline unless it covers a different unmet need.
- Given a trade that requests one of our bookings or includes a future payment, when its impact cannot be verified safely, then decline.
- Given identical structured terms, when the other player changes the text of the note, then the decision stays the same.
