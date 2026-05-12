import os
import unittest

from cryptography.fernet import Fernet


os.environ.setdefault("REDIS_HOST", "localhost")
os.environ.setdefault("REDIS_PORT", "6379")
os.environ.setdefault("DATABASE_URL", "sqlite:///:memory:")
os.environ.setdefault("FERNET_KEY", Fernet.generate_key().decode("utf-8"))

from backend.config.database import Base, SessionLocal, engine
from backend.entities import AnalysisResult, Bed
from backend.services.analysis_result_service import save_analysis_result_db
from backend.services import risk_event_service
from backend.utils import crypto
from backend.utils.gorilla import compress_float64_sequence


class FakeRedis:
    def __init__(self):
        self.hashes = {}
        self.lists = {}

    def exists(self, key):
        return int(key in self.hashes)

    def hset(self, key, mapping):
        self.hashes.setdefault(key, {}).update(mapping)

    def hgetall(self, key):
        return dict(self.hashes.get(key, {}))

    def delete(self, key):
        self.hashes.pop(key, None)
        self.lists.pop(key, None)

    def rpush(self, key, value):
        self.lists.setdefault(key, []).append(value)

    def lrange(self, key, start, end):
        values = self.lists.get(key, [])

        if end == -1:
            end = len(values) - 1

        return values[start:end + 1]

    def expire(self, key, seconds):
        return True

    def llen(self, key):
        return len(self.lists.get(key, []))


class CryptoFlowTestCase(unittest.TestCase):
    def setUp(self):
        Base.metadata.drop_all(bind=engine)
        Base.metadata.create_all(bind=engine)
        crypto.get_fernet.cache_clear()

    def tearDown(self):
        Base.metadata.drop_all(bind=engine)

    def test_encrypt_log_round_trip(self):
        plaintext = b"sensitive-log"

        encrypted = crypto.encrypt_log(plaintext)

        self.assertNotEqual(encrypted, plaintext)
        self.assertEqual(crypto.decrypt_log(encrypted), plaintext)

    def test_risk_event_summary_stays_plaintext_in_redis(self):
        fake_redis = FakeRedis()
        original_redis = risk_event_service.redis_client
        risk_event_service.redis_client = fake_redis

        try:
            risk_event_service.start_risk_event(
                node_id="node-1",
                pre_scores=[0.1, 0.2],
                trigger_fields={
                    "node_id": "node-1",
                    "risk_score": 0.9,
                },
            )
            risk_event_service.append_post_risk_score("node-1", 0.8)
            risk_event_service.save_sllm_summary_to_event(
                node_id="node-1",
                sllm_summary="환자 낙상 위험이 감지되었습니다.",
                sllm_timestamp=1711111111,
            )

            stored_summary = fake_redis.hgetall(
                risk_event_service.event_active_key("node-1")
            )["sllm_summary"]

            self.assertEqual(
                stored_summary,
                "환자 낙상 위험이 감지되었습니다.",
            )

            trigger_fields, risk_scores = risk_event_service.get_completed_event_data(
                "node-1"
            )

            self.assertEqual(
                trigger_fields["sllm_summary"],
                "환자 낙상 위험이 감지되었습니다.",
            )
            self.assertEqual(trigger_fields["sllm_timestamp"], 1711111111)
            self.assertEqual(risk_scores, [0.1, 0.2, 0.9, 0.8])
        finally:
            risk_event_service.redis_client = original_redis

    def test_analysis_result_db_encrypts_only_secure_log(self):
        db = SessionLocal()

        try:
            db.add(
                Bed(
                    bed_id="bed-1",
                    node_id="node-1",
                    nickname="테스트 병상",
                    age=72,
                    disease="none",
                )
            )
            db.commit()

            result = save_analysis_result_db(
                db=db,
                fields={
                    "node_id": "node-1",
                    "sllm_summary": "낙상 위험 요약",
                    "sllm_timestamp": 1711111111,
                },
                risk_scores=[0.1, 0.4, 0.9],
            )
            db.commit()

            stored = db.query(AnalysisResult).filter_by(id=result.id).one()

            self.assertEqual(
                stored.sllm_summary,
                "낙상 위험 요약",
            )
            self.assertEqual(
                crypto.decrypt_log(stored.secure_log),
                compress_float64_sequence([0.1, 0.4, 0.9]),
            )
        finally:
            db.close()


if __name__ == "__main__":
    unittest.main()
