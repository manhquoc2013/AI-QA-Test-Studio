"""Spec-derived test data for M-002 acceptance tests.

- EXAMPLE_ARTIFACT_42: the §4.2 example artifact, transcribed verbatim (docs/MASTER_SPECIFICATION.md §4.2).
- CASE_MINIMUM: the §3 Step-4 minimum field set for a TestCase (automation_ref is NOT in the minimum list).
- Factories build §4.2-shaped payload dicts for batch/tree scenarios.

Not collected by pytest (filename matches no test glob).
"""
import copy

EXAMPLE_ARTIFACT_42 = {
    "sop_version": "1.0",
    "project_id": "proj-web-portal",
    "stories": [
        {
            "story_id": "ST-AUTH-01",
            "title": "Đăng nhập hệ thống bằng tài khoản và xác thực OTP",
            "scenarios": [
                {
                    "scenario_id": "SC-AUTH-01-02",
                    "title": "Khóa đăng nhập tạm thời khi nhập sai OTP 5 lần liên tiếp",
                    "test_cases": [
                        {
                            "case_id": "TC-AUTH-005",
                            "title": "Xác minh khóa 15 phút sau lần nhập sai OTP thứ 5",
                            "objective": "Đảm bảo hệ thống chặn brute-force OTP đúng giới hạn 5 lần và thời gian khóa 15 phút",
                            "test_type": "negative",
                            "priority": "High",
                            "binding_status": "UNBOUND",
                            "review_flag": "VERIFIED",
                            "preconditions": ["Tài khoản hợp lệ đang ở bước nhập mã OTP 6 chữ số"],
                            "test_data": {"wrong_otp": "000000", "max_attempts": 5, "lock_minutes": 15},
                            "steps": [
                                {
                                    "step_no": 1,
                                    "action": "Nhập sai mã OTP lần thứ 1 đến lần thứ 4 và bấm Xác nhận",
                                    "input_data": "000000",
                                    "expected_result": "Hiển thị thông báo mã OTP không đúng và còn số lượt thử tương ứng",
                                },
                                {
                                    "step_no": 2,
                                    "action": "Nhập sai mã OTP lần thứ 5 và bấm Xác nhận",
                                    "input_data": "000000",
                                    "expected_result": "Hệ thống thông báo khóa tạm thời 15 phút và vô hiệu hóa thao tác xác nhận OTP",
                                },
                            ],
                            "postconditions": ["Trạng thái phiên đăng nhập chuyển sang bị khóa tạm thời trong 15 phút"],
                            "automation_ref": {
                                "framework": "playwright-python",
                                "page_object": "pages/login_otp_page.py",
                                "test_file": "tests/auth/test_otp_lockout.py",
                                "bound_elements": [],
                            },
                        }
                    ],
                }
            ],
        }
    ],
}

# §3 Bước 4 — tối thiểu mỗi TestCase: case_id, title, objective, test_type, priority,
# preconditions, test_data, steps, postconditions, binding_status, review_flag.
CASE_MINIMUM = {
    "case_id": "TC-X",
    "title": "Test case X",
    "objective": "Objective X",
    "test_type": "functional",
    "priority": "High",
    "preconditions": [],
    "test_data": {},
    "steps": [{"step_no": 1, "action": "Act", "input_data": "", "expected_result": "Result"}],
    "postconditions": [],
}


def make_case(case_id, **overrides):
    """A §3-minimum case payload with overrides (e.g. review_flag='ASSUMPTION_NEEDS_REVIEW')."""
    payload = copy.deepcopy(CASE_MINIMUM)
    payload["case_id"] = case_id
    payload.update(overrides)
    return payload


def make_artifact(project_id, stories_spec):
    """Build a §4.2-shaped artifact dict.

    stories_spec: [(story_id, [(scenario_id, [case_id, ...]), ...]), ...]
    """
    return {
        "sop_version": "1.0",
        "project_id": project_id,
        "stories": [
            {
                "story_id": story_id,
                "title": f"Story {story_id}",
                "scenarios": [
                    {
                        "scenario_id": scenario_id,
                        "title": f"Scenario {scenario_id}",
                        "test_cases": [make_case(case_id) for case_id in case_ids],
                    }
                    for scenario_id, case_ids in scenarios
                ],
            }
            for story_id, scenarios in stories_spec
        ],
    }


def seed_project(conn, project_id, now="2026-11-30T00:00:00Z"):
    """Insert a minimal project row so FK-constrained tests have a parent."""
    conn.execute(
        "INSERT INTO projects (id, name, created_at, updated_at) VALUES (?, ?, ?, ?)",
        (project_id, project_id, now, now),
    )
    conn.commit()
