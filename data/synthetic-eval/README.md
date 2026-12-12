# Synthetic evaluation fixtures

Every `.bench` file in this directory is tagged `synthetic-evaluation`. These generated files exist only to evaluate SENTINEL; they are not production designs or representative examples of real attacks. Each circuit has a separate `.labels.json` file. The passive detector does not read label files.

The builder uses one textbook AND-style trigger and one XOR payload, without detector feedback or trigger-input search. Derived cases inherit their base circuit's equivalence group.
