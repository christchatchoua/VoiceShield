from ml.text.model import get_detector

text = "As an AI language model, I do not have personal opinions or feelings, but I can provide information based on patterns in data."

d = get_detector()
result = d.predict(text)
print(result)