"""Person matte with MediaPipe Selfie Segmentation (Apache-2.0), run locally with ai-edge-litert."""
import os, numpy as np, cv2
from ai_edge_litert.interpreter import Interpreter
from effects import W, H
MODEL = os.path.join(os.path.dirname(__file__), 'models', 'selfie_segmentation.tflite')

class Matte:
    def __init__(self, model=MODEL):
        self.it = Interpreter(model_path=model); self.it.allocate_tensors()
        self.i = self.it.get_input_details()[0]['index']; self.o = self.it.get_output_details()[0]['index']
    def __call__(self, f, state):
        """returns (small matte 540x960, full-size matte HxW); state keeps temporal smoothing"""
        q = cv2.resize(f, (540, 960), interpolation=cv2.INTER_AREA)
        s = cv2.resize(cv2.cvtColor(q, cv2.COLOR_BGR2RGB), (256, 256)).astype(np.float32) / 255
        self.it.set_tensor(self.i, s[None]); self.it.invoke(); m = cv2.resize(self.it.get_tensor(self.o)[0, :, :, 0], (540, 960))
        if 'prev' in state: m = .6 * m + .4 * state['prev']
        state['prev'] = m
        m = np.clip((m - .15) / .3, 0, 1).astype(np.float32)
        m = cv2.dilate(m, np.ones((7, 7), np.uint8))          # keep arms and hands sharp
        m = np.clip(cv2.GaussianBlur(cv2.ximgproc.guidedFilter(q, m, 8, 1e-3), (0, 0), 2), 0, 1)
        return m, cv2.resize(m, (W, H))
    @staticmethod
    def soft_background(f, m):
        """light background blur, person untouched"""
        q = cv2.resize(f, (540, 960), interpolation=cv2.INTER_AREA)
        b = cv2.resize(cv2.GaussianBlur(q, (0, 0), 2.5), (W, H))
        M3 = cv2.resize(m, (W, H))[..., None]
        return (f * M3 + b * (1 - M3)).astype(np.uint8)
