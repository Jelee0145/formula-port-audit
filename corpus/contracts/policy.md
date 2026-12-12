# Operator policies · 算子约定 v1
NEAR attends only to keys whose absolute age (query position minus key position) is in [0,b], including both endpoints.
ALL permits every key at or before the query position.
MACRO averages token costs inside each offsets interval and then takes the arithmetic mean over intervals. A token cost is KL(teacher || student), summed over classes.
MICRO averages those same token costs over all packed rows, independent of interval lengths.
