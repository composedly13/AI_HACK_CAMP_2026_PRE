import torch
import torch.nn as nn

class CSINet(nn.Module):
    def __init__(self, num_classes=4, window_size=20):
        super(CSINet, self).__init__()
        self.window_size = window_size
        
        # 특징 추출: (Batch, 64, 20) -> (Batch, 32, 10)
        self.conv_block = nn.Sequential(
            nn.Conv1d(64, 32, kernel_size=3, padding=1),
            nn.BatchNorm1d(32),
            nn.ReLU(),
            nn.MaxPool1d(2)
        )
        
        # 분류기
        self.fc = nn.Sequential(
            nn.Linear(32 * (window_size // 2), 128),
            nn.ReLU(),
            nn.Dropout(0.3),
            nn.Linear(128, 64) # 특징 벡터 추출 지점
        )
        self.classifier = nn.Linear(64, num_classes)

    def forward(self, x):
        # x shape: (Batch, Window, 64) -> (Batch, 64, Window)
        x = x.permute(0, 2, 1)
        x = self.conv_block(x)
        x = torch.flatten(x, 1)
        
        feat = self.fc(x)
        logits = self.classifier(feat)
        return logits, feat