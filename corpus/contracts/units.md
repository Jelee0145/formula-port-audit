# Device conventions · 设备说明 v1
Sampler F has a one-sample clock. Sampler G has a two-sample clock. Window length equals one clock plus one sample, stride equals one clock, implicit zero padding is one sample on each side.
Wave buffers hold real samples only, including any zero readings. The emitted sequence contains one arithmetic mean per window. The rightmost window stops at the end of the padded buffer.
Sensor M represents 4 millimetres per tensor unit. Sensor N represents 2 millimetres per tensor unit. Physical tolerance is 4 millimetres for both.
Gauge inputs are residuals in tensor units. The scalar penalty is Smooth L1 against zero with the active knee and gain. Channel slots are nonnegative integers.
