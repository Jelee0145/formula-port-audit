# Profile hierarchy · 配置继承 v1
Apply parent fields first, then child fields, then only the patch bound by the build. Omitted fields persist. Runtime exceptions take precedence over these fields.
shore defaults to tail=drop, edge=zero. coast extends shore and sets tail=drain.
lab defaults to knee=one, gain=unit. bench extends lab and sets knee=physical.
edge=zero counts implicit padding in the window divisor. edge=valid excludes it. tail=drop uses floor, tail=drain uses ceil for the output length.
knee=one selects beta=1. knee=physical converts the physical tolerance to tensor units. gain=unit keeps Smooth L1 unchanged. gain=area multiplies it by the effective beta.
