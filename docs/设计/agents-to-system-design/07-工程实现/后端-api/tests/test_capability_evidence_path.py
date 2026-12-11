"""产物路径：项目组(写死)/真实系统项目/系统模块(写死)/模块/功能/R1…R5。"""

from __future__ import annotations

from app.platform.workspace import (
    PRIOR_DATA_DIRNAME,
    PROJECT_GROUPS_DIRNAME,
    SUPPLEMENT_DOCS_DIRNAME,
    SYSTEM_MODULES_DIRNAME,
    SYSTEM_RULES_DIRNAME,
    capability_code_dir,
    capability_function_dir,
    capability_project_dir,
    reverse_evidence_dir,
    workspace_root,
)


def test_reverse_evidence_under_function_r1(tmp_path, monkeypatch):
    monkeypatch.setenv("ARW_WORKSPACE_ROOT", str(tmp_path / "ws"))
    ev = reverse_evidence_dir(
        project_name="金蝶云星空",
        module_name="公共资料",
        function_name="业务员列表",
        job_id="job-demo-001",
    )
    rel = ev.relative_to(workspace_root()).as_posix()
    assert (
        rel
        == f"{PROJECT_GROUPS_DIRNAME}/金蝶云星空/{SYSTEM_MODULES_DIRNAME}/公共资料/业务员列表/R1"
    )
    assert ev.is_dir()
    # job_id 不入路径（只留一份）
    assert "job-demo-001" not in rel
    fn = capability_function_dir(
        project_name="金蝶云星空",
        module_name="公共资料",
        function_name="业务员列表",
    )
    assert (fn / "R1").is_dir()
    assert (fn / "R5" / "代码包").is_dir()
    code = capability_code_dir(
        project_name="金蝶云星空",
        module_name="公共资料",
        function_name="业务员列表",
    )
    assert code.relative_to(workspace_root()).as_posix().endswith("R5/代码包")


def test_project_scaffold_has_fixed_dirs(tmp_path, monkeypatch):
    monkeypatch.setenv("ARW_WORKSPACE_ROOT", str(tmp_path / "ws"))
    proj = capability_project_dir(project_name="金蝶云星空")
    assert (proj / SYSTEM_MODULES_DIRNAME).is_dir()
    assert (proj / PRIOR_DATA_DIRNAME).is_dir()
    assert (proj / SYSTEM_RULES_DIRNAME).is_dir()
    assert (proj / SUPPLEMENT_DOCS_DIRNAME).is_dir()
