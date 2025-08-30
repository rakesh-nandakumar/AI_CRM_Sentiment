import os, threading, tweepy
from queue import Queue
from nlp.i18n import detect_lang, GeminiTranslator
from ml.sentiment import predict

BEARER = os.getenv("TWITTER_BEARER_TOKEN")

class BrandStream(tweepy.StreamingClient):
    def __init__(self, bearer_token: str, out_q: Queue, translator: GeminiTranslator,
                 user_id: int, on_contact=None):
        super().__init__(bearer_token, wait_on_rate_limit=True)
        self.out_q, self.translator, self.user_id, self.on_contact = out_q, translator, user_id, on_contact

    # Use on_response to access expansions (authors)
    def on_response(self, response):
        try:
            tweet = response.data
            users = {u.id: u for u in (response.includes.get("users", []) if response.includes else [])}
            author = users.get(tweet.author_id) if hasattr(tweet, "author_id") else None
            handle = f"@{getattr(author, 'username', '')}" if author else ""
            display_name = getattr(author, "name", None)
            text = tweet.text
            lang = getattr(tweet, "lang", None) or detect_lang(text)
                        
            try:
                eng = text if lang == "en" else self.translator.translate_to_en(text, src=lang)[0]
            except Exception:
                eng = text  # Fallback to original text
                            
            s = predict(eng)

            # Optional CRM upsert callback
            if callable(self.on_contact):
                try:
                    self.on_contact(user_id=self.user_id,
                                    platform_user_id=str(getattr(tweet, "author_id", "")),
                                    handle=handle, display_name=display_name, lang=lang,
                                    label=s["label"], prob=s["prob"])
                except Exception:
                    pass

            self.out_q.put({
                "user_id": self.user_id,
                "tweet_id": tweet.id,
                "author_id": str(getattr(tweet, "author_id", "")),
                "author_handle": handle,
                "text": text,
                "lang": lang,
                "translated_text": None if lang == "en" else eng,
                "label": s["label"],
                "prob": s["prob"],
                "created_at": getattr(tweet, "created_at", None)
            })
        except Exception as e:
            print(f"Error processing tweet: {e}")

def start_stream(user_id: int, hashtags: list[str], on_contact=None) -> Queue:
    q = Queue()
        
    try:
        translator = GeminiTranslator()
    except Exception:
        translator = None  # Will use original text if translation fails
            
    stream = BrandStream(BEARER, q, translator, user_id=user_id, on_contact=on_contact)

    try:
        rules = stream.get_rules().data or []
        if rules:
            stream.delete_rules([r.id for r in rules])
    except tweepy.Forbidden:
        raise Exception("Twitter API access denied. Ensure your app is attached to a Project in the Twitter Developer Portal.")
    except Exception:
        pass

    query = " OR ".join(hashtags)
    try:
        stream.add_rules(tweepy.StreamRule(query))
    except tweepy.Forbidden:
        raise Exception("Twitter API access denied. Ensure your app is attached to a Project in the Twitter Developer Portal.")
    
    t = threading.Thread(
        target=stream.filter,
        kwargs={"tweet_fields": ["created_at", "lang", "author_id"],
                "user_fields": ["username", "name"],
                "expansions": ["author_id"]},
        daemon=True
    )
    t.start()
    return q