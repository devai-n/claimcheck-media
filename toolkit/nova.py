# builds the channel voice "Nova" = Kokoro af_heart 70% + af_bella 30% (fixed for every video)
import os, numpy as np
from kokoro_onnx import Kokoro
TK = os.path.dirname(os.path.abspath(__file__))
k = Kokoro(f"{TK}/models/kokoro-v1.0.int8.onnx", f"{TK}/models/voices-v1.0.bin")
nova = (0.7*k.get_voice_style("af_heart") + 0.3*k.get_voice_style("af_bella")).astype(np.float32)
np.save(f"{TK}/nova.npy", nova); print("nova.npy", nova.shape)
