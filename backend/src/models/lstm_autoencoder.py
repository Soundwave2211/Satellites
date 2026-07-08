from __future__ import annotations

import numpy as np
import torch
from torch import nn
from torch.utils.data import DataLoader, TensorDataset


class _LSTMAutoencoderNet(nn.Module):
    def __init__(self, n_features: int, hidden: int = 40) -> None:
        super().__init__()
        self.encoder = nn.LSTM(n_features, hidden, batch_first=True)
        self.decoder = nn.LSTM(hidden, hidden, batch_first=True)
        self.output = nn.Linear(hidden, n_features)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        encoded, _ = self.encoder(x)
        decoded, _ = self.decoder(encoded)
        return self.output(decoded)


class LSTMAutoencoder:
    def __init__(self, epochs: int = 4, batch_size: int = 64) -> None:
        self.epochs = epochs
        self.batch_size = batch_size
        self.model: _LSTMAutoencoderNet | None = None
        self.threshold = 0.5

    def fit(self, sequences: np.ndarray) -> dict:
        if len(sequences) == 0 or sequences.shape[-1] == 0:
            return {"trained": False, "reason": "No sequence features available."}
        self.model = _LSTMAutoencoderNet(sequences.shape[-1])
        opt = torch.optim.AdamW(self.model.parameters(), lr=1e-3)
        loss_fn = nn.MSELoss()
        loader = DataLoader(TensorDataset(torch.tensor(sequences, dtype=torch.float32)), batch_size=self.batch_size, shuffle=True)
        losses = []
        for _ in range(self.epochs):
            for (batch,) in loader:
                opt.zero_grad()
                loss = loss_fn(self.model(batch), batch)
                loss.backward()
                opt.step()
                losses.append(float(loss.detach()))
        scores = self.reconstruction_scores(sequences)
        self.threshold = float(np.percentile(scores, 90))
        return {"trained": True, "loss": float(np.mean(losses) if losses else 0), "threshold": self.threshold}

    def reconstruction_scores(self, sequences: np.ndarray) -> np.ndarray:
        if self.model is None or len(sequences) == 0:
            return np.zeros(len(sequences))
        self.model.eval()
        with torch.no_grad():
            x = torch.tensor(sequences, dtype=torch.float32)
            pred = self.model(x)
            return torch.mean((pred - x) ** 2, dim=(1, 2)).numpy()

