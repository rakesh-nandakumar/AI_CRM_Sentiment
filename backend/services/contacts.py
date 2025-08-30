from sqlalchemy.orm import Session
from models.crm_contact import CRMContact

def upsert_contact(session: Session, *, user_id: int, platform_user_id: str, handle: str,
                   display_name: str | None, lang: str | None, label: str, prob: float) -> None:
    c = session.query(CRMContact).filter_by(user_id=user_id, platform_user_id=str(platform_user_id)).one_or_none()
    if c is None:
        c = CRMContact(user_id=user_id, platform_user_id=str(platform_user_id),
                       handle=handle or "", display_name=display_name, lang=lang or "en",
                       total_posts=0, pos_posts=0, neg_posts=0)
        session.add(c)
    c.total_posts += 1
    (setattr(c, "pos_posts", c.pos_posts + 1) if label == "POS" else setattr(c, "neg_posts", c.neg_posts + 1))
    c.last_sentiment, c.last_prob = label, float(prob)
    if lang: c.lang = lang
    session.commit()