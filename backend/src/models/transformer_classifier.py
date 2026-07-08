from __future__ import annotations

import numpy as np
import torch
from sklearn.preprocessing import LabelEncoder
from torch import nn
from torch.utils.data import DataLoader, TensorDataset


class _TransformerClassifierNet(nn.Module):
    def __init__(self, n_features: int, n_classes: int, hidden: int = 48) -> None:
        super().__init__()
        self.input = nn.Linear(n_features, hidden)
        layer = nn.TransformerEncoderLayer(d_model=hidden, nhead=4, dim_feedforward=96, batch_first=True)
        self.encoder = nn.TransformerEncoder(layer, num_layers=2)
        self.head = nn.Linear(hidden, n_classes)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        encoded = self.encoder(self.input(x)).mean(dim=1)
        return self.head(encoded)


class TransformerSequenceClassifier:
    def __init__(self, epochs: int = 5, batch_size: int = 64) -> None:
        self.epochs = epochs
        self.batch_size = batch_size
        self.model: _TransformerClassifierNet | None = None
        self.encoder = LabelEncoder()
        self.is_trained = False

    def fit(self, sequences: np.ndarray, labels: np.ndarray) -> dict:
        if len(sequences) == 0 or labels is None:
            return {"trained": False, "reason": "No sequence labels available."}
        usable = np.asarray(labels[: len(sequences)]).astype(str)
        if len(set(usable)) < 2:
            return {"trained": False, "reason": "Only one fault class was available."}
        y = self.encoder.fit_transform(usable)
        self.model = _TransformerClassifierNet(sequences.shape[-1], len(self.encoder.classes_))
        opt = torch.optim.AdamW(self.model.parameters(), lr=1e-3)
        loss_fn = nn.CrossEntropyLoss()
        loader = DataLoader(
            TensorDataset(torch.tensor(sequences, dtype=torch.float32), torch.tensor(y, dtype=torch.long)),
            batch_size=self.batch_size,
            shuffle=True,
        )
        losses = []
        for _ in range(self.epochs):
            for batch, target in loader:
                opt.zero_grad()
                loss = loss_fn(self.model(batch), target)
                loss.backward()
                opt.step()
                losses.append(float(loss.detach()))
        self.is_trained = True
        return {"trained": True, "classes": self.encoder.classes_.tolist(), "loss": float(np.mean(losses) if losses else 0)}

    def predict(self, sequences: np.ndarray) -> tuple[str, float]:
        if not self.is_trained or self.model is None or len(sequences) == 0:
            return "uncertain", 0.0
        self.model.eval()
        with torch.no_grad():
            logits = self.model(torch.tensor(sequences, dtype=torch.float32))
            probs = torch.softmax(logits, dim=1).mean(dim=0).numpy()
        idx = int(np.argmax(probs))
        return str(self.encoder.inverse_transform([idx])[0]), float(probs[idx])

