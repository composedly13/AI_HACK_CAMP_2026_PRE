import torch
import collections
import json

class CSIInference:
    def __init__(self, model_path, window_size=20):
        self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        self.window_size = window_size
        self.buffer = collections.deque(maxlen=window_size)
        
        # 모델 로드
        self.model = CSINet(window_size=window_size).to(self.device)
        # self.model.load_state_dict(torch.load(model_path))
        self.model.eval()

    def update_and_predict(self, raw_csi_list):
        # 1. 버퍼 업데이트 (인근님이 보내준 1차원 리스트)
        self.buffer.append(raw_csi_list)
        
        # 2. 윈도우가 꽉 차지 않았으면 스킵
        if len(self.buffer) < self.window_size:
            return None
        
        # 3. 텐서 변환 (Batch, Window, Subcarrier)
        input_data = torch.FloatTensor(list(self.buffer)).unsqueeze(0).to(self.device)
        
        with torch.no_grad():
            logits, feat = self.model(input_data)
            prob = torch.softmax(logits, dim=1)
            pred = torch.argmax(prob, dim=1).item()
            
        return {
            "class": pred,
            "prob": prob[0][pred].item(),
            "feature": feat.squeeze().tolist()
        }