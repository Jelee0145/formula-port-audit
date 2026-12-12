# Version overrides · 覆盖记录 v1
Patch 31 sets edge=valid. Patch 32 sets edge=zero and tail=drop.
Patch 51 sets gain=area. Patch 52 sets gain=unit and knee=one.
For sampler G only, a sealed buffer forces tail=drop without changing edge. A buffer is sealed iff the trailer bit is set.
For sensor N only, the reference channel forces knee=one before computing gain. A reference channel is identified by slot 0.
