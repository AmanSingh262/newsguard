try:
    from transformers import AutoTokenizer, AutoModelForSequenceClassification
    import torch
    import torch.nn.functional as F
except (ImportError, OSError) as e:
    print(f"Warning: AI libraries not found or failed to load. AI features will be disabled. Error: {e}")
    torch = None

import nltk

class NewsDetector:
    def __init__(self, model_name="elvis/fake-news-bert-detector"):
        if torch is None:
            print("AI functionalities are disabled due to missing libraries.")
            return

        print(f"Loading model: {model_name}...")
        try:
            self.tokenizer = AutoTokenizer.from_pretrained(model_name)
            self.model = AutoModelForSequenceClassification.from_pretrained(model_name)
            self.model.eval() # Set to evaluation mode
            print("Model loaded successfully.")
        except Exception as e:
            print(f"Error loading model: {e}")
            self.model = None

        # Ensure NLTK data is available
        try:
            nltk.data.find('tokenizers/punkt')
        except LookupError:
            print("Downloading NLTK punkt tokenizer...")
            nltk.download('punkt')
            nltk.download('punkt_tab')

    def _predict_text(self, text):
        if torch is None or self.model is None:
             return { "label": "UNKNOWN", "confidence": 0.0, "scores": {"fake": 0, "real": 0} }

        inputs = self.tokenizer(text, return_tensors="pt", truncation=True, padding=True, max_length=512)
        with torch.no_grad():
            outputs = self.model(**inputs)
            probabilities = F.softmax(outputs.logits, dim=1)
            
        # Assuming label 0 is Fake and label 1 is Real (Typical for these datasets, but varies. 
        # For 'elvis/fake-news-bert-detector', usually label 0 is 'fake', 1 is 'real')
        # We will retrieve the label map from config if possible, or assume.
        fake_score = probabilities[0][0].item()
        real_score = probabilities[0][1].item()
        
        predicted_class_id = torch.argmax(probabilities).item()
        label = self.model.config.id2label[predicted_class_id] # Uses model's internal config for labels
        
        return {
            "label": label,
            "confidence": max(fake_score, real_score),
            "scores": {"fake": fake_score, "real": real_score}
        }

    def predict_article(self, text):
        """
        Splits article into sentences and predicts credibility for each.
        """
        sentences = nltk.sent_tokenize(text)
        results = []
        
        for sentence in sentences:
            if not sentence.strip():
                continue
            prediction = self._predict_text(sentence)
            results.append({
                "text": sentence,
                "label": prediction["label"],
                "confidence": prediction["confidence"]
            })
            
        return results

    def is_fake(self, headline):
        """
        Quick check for a headline. Returns True if Fake, False if Real.
        """
        prediction = self._predict_text(headline)
        # Check if label indicates fake. Adjust string matching based on model config.
        # Usually labels are 'FAKE', 'REAL' or 'Label_0', 'Label_1'
        label = prediction["label"].upper()
        return "FAKE" in label or label == "LABEL_0"
