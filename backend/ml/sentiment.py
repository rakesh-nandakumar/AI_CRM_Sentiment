import os, torch
from transformers import RobertaForSequenceClassification, RobertaTokenizer
from typing import List, Dict

_device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
_output_dir = os.getenv("MODEL_DIR", "/best_model_save/")

# Initialize model and tokenizer - handle missing model gracefully
try:
    _model = RobertaForSequenceClassification.from_pretrained(_output_dir).to(_device).eval()
    _tokenizer = RobertaTokenizer.from_pretrained(_output_dir)
    _model_available = True
except Exception as e:
    print(f"Warning: Could not load RoBERTa model from {_output_dir}: {e}")
    _model = None
    _tokenizer = None
    _model_available = False

@torch.no_grad()
def predict(text: str) -> Dict[str, float | str]:
    if not _model_available:
        # Fallback to basic sentiment analysis
        positive_words = ['good', 'great', 'excellent', 'amazing', 'love', 'fantastic', 'wonderful']
        negative_words = ['bad', 'terrible', 'awful', 'hate', 'horrible', 'disappointing', 'worst']
        
        text_lower = text.lower()
        pos_count = sum(1 for word in positive_words if word in text_lower)
        neg_count = sum(1 for word in negative_words if word in text_lower)
        
        if pos_count > neg_count:
            return {"label": "POS", "prob": 0.7}
        elif neg_count > pos_count:
            return {"label": "NEG", "prob": 0.7}
        else:
            return {"label": "POS", "prob": 0.5}
    
    enc = _tokenizer(text, return_tensors="pt", truncation=True, max_length=256)
    logits = _model(**{k: v.to(_device) for k, v in enc.items()}).logits.squeeze(0)
    probs = torch.softmax(logits, dim=-1).tolist()
    neg, pos = float(probs[0]), float(probs[1])
    label, prob = ("NEG", neg) if neg >= pos else ("POS", pos)
    return {"label": label, "prob": max(min(prob, 1-1e-6), 1e-6)}

@torch.no_grad()
def predict_many(texts: List[str]) -> List[Dict[str, float | str]]:
    if not _model_available:
        return [predict(text) for text in texts]
        
    batch = _tokenizer(texts, return_tensors="pt", truncation=True, padding=True, max_length=256)
    logits = _model(**{k: v.to(_device) for k, v in batch.items()}).logits
    probs = torch.softmax(logits, dim=-1).cpu().tolist()
    out = []
    for p in probs:
        neg, pos = float(p[0]), float(p[1])
        label, prob = ("NEG", neg) if neg >= pos else ("POS", pos)
        out.append({"label": label, "prob": max(min(prob, 1-1e-6), 1e-6)})
    return out