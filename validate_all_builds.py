from pathlib import Path
import subprocess
import tempfile
import shutil
import sys

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "vendor" / "jsoncpp"
BASE = "93acc7b155048f1a66c43235cc205519f1e7a6ea"

TASKS = [
    "task_01",
    "task_02",
    "task_03",
    "task_04",
    "task_05",
]

def run(args, cwd=None):
    print("\n>", " ".join(map(str, args)), flush=True)
    subprocess.run(args, cwd=cwd, check=True)

def validate_task(task_name):
    task = ROOT / "tasks" / task_name
    print("\n" + "=" * 65)
    print("VALIDATING", task_name)
    print("=" * 65)

    with tempfile.TemporaryDirectory(
        prefix=f"forge5-{task_name}-",
        dir=ROOT
    ) as temp:
        work = Path(temp) / "jsoncpp"

        run([
            "git", "clone", "--no-hardlinks",
            "--no-checkout", str(SOURCE), str(work)
        ])

        run(["git", "checkout", "--detach", BASE], cwd=work)

        actual = subprocess.check_output(
            ["git", "rev-parse", "HEAD"],
            cwd=work,
            text=True
        ).strip()

        if actual != BASE:
            raise RuntimeError(f"{task_name}: incorrect base commit")

        patch = task / "solution" / "solution.patch"
        run(["git", "apply", "--check", str(patch)], cwd=work)
        run(["git", "apply", str(patch)], cwd=work)

        test_source = task / "tests" / "feature_test.cpp"
        destination = (
            work / "src" / "test_lib_json" / "forge5_feature_test.cpp"
        )
        shutil.copy2(test_source, destination)

        cmake_file = work / "src" / "test_lib_json" / "CMakeLists.txt"

        with cmake_file.open("a", encoding="utf-8") as f:
            f.write("""

# Forge5 isolated feature test
add_executable(forge5_feature_test forge5_feature_test.cpp)
if(BUILD_SHARED_LIBS)
  target_link_libraries(forge5_feature_test jsoncpp_lib)
else()
  target_link_libraries(forge5_feature_test jsoncpp_static)
endif()
""")

        build = work / "build-forge5"

        run([
            "cmake", "-S", str(work), "-B", str(build),
            "-DJSONCPP_WITH_TESTS=ON",
            "-DJSONCPP_WITH_POST_BUILD_UNITTEST=OFF"
        ])

        run([
            "cmake", "--build", str(build),
            "--config", "Debug",
            "--target", "forge5_feature_test", "jsoncpp_test",
            "--parallel", "2"
        ])

        exe = build / "bin" / "Debug" / "forge5_feature_test.exe"

        if not exe.exists():
            raise RuntimeError(f"{task_name}: feature executable missing")

        run([str(exe)], cwd=work)

        run([
            "ctest", "--test-dir", str(build),
            "-C", "Debug",
            "-R", "jsoncpp_test",
            "--output-on-failure"
        ])

        print(f"\n{task_name}: ALL CHECKS PASSED")

results = {}

for task_name in TASKS:
    try:
        validate_task(task_name)
        results[task_name] = "PASS"
    except Exception as exc:
        print(f"\n{task_name}: FAILED")
        print(exc)
        results[task_name] = "FAIL"

print("\n" + "=" * 65)
print("FORGE5 BUILD VALIDATION SUMMARY")
print("=" * 65)

for task, result in results.items():
    print(f"{task}: {result}")

passed = sum(value == "PASS" for value in results.values())
print(f"\nTOTAL: {passed}/{len(TASKS)} passed")

if passed != len(TASKS):
    sys.exit(1)

print("\nALL FIVE TASKS VALIDATED SUCCESSFULLY.")
