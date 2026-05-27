# 用途：提供本机自动化执行链路的 pytest 冒烟测试样例。
# 命名原因：test_smoke 是 pytest 识别的测试命名，smoke 表示冒烟测试。
def test_local_python_runner_is_available():
    assert True


def test_basic_platform_math_for_smoke():
    passed_cases = 3
    total_cases = 3
    assert int((passed_cases / total_cases) * 100) == 100


def test_sample_api_contract_shape():
    payload = {"service": "灵测AI", "runner": "pytest", "status": "ready"}
    assert payload["runner"] == "pytest"
    assert payload["status"] == "ready"
