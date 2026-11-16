from adapt_vision.experiments.reproduce import choose_campaigns, reproduce


def _view(id_, condition, accepted, auroc=0.9):
    return {"id": id_, "condition": condition, "accepted": accepted, "category": "capsule",
            "seed": 11, "policy": "fixed", "incumbent_config": {}, "incumbent_auroc": auroc}


def test_choice_is_one_campaign_per_condition_independent_of_results():
    views = [_view("c2", "clean", 1, 0.99), _view("c1", "clean", 1, 0.5),
             _view("c3", "blur_s1", 0), _view("c4", "blur_s1", 2)]
    assert [v["id"] for v in choose_campaigns(views, ["clean", "blur_s1"])] == ["c1", "c4"]


def test_reproduction_compares_within_tolerance_using_a_fresh_cache(tmp_path):
    seen = []

    class Evaluator:
        def __init__(self, cache):
            self.cache = cache

        def evaluate(self, config, condition):
            (self.cache / "features").mkdir()
            (self.cache / "features" / "a.npy").write_bytes(b"x")
            return {"auroc": 0.9 + 5e-7}

    def factory(category, seed, cache):
        seen.append(cache)
        assert not any(cache.iterdir())  # önbellek boş başlar
        return Evaluator(cache)

    report = reproduce([_view("c1", "clean", 1)], factory)
    assert report["ok"] and report["runs"][0]["cold_cache_features_computed"] == 1
    assert not seen[0].exists()  # geçici önbellek silindi
    bad = reproduce([_view("c1", "clean", 1, auroc=0.8)], factory)
    assert not bad["ok"]
