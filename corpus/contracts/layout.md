# Interface layouts · 接口布局 v1
RING-B exports S keys oldest first with absolute positions base+j. Its L queries are the last L entries of the same interval, 1 ≤ L ≤ S. Block width b=2.
PREFIX exports S ordered keys. The first L entries are queries. Block width b=4.
AMBER packs only valid tokens, sequence by sequence, into P rows. Teacher field t contains positive probabilities summing to one per row. Offsets delimit B nonempty sequences.
JADE has the same packing and offsets as AMBER but stores natural log probabilities in t.
