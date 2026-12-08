
import asyncio
import uuid


class DockerSandboxRunner:
    def __init__(
        self,
        image: str = "acd-python-sandbox:latest",
        timeout_seconds: int = 120,
    ) -> None:
        self.image = image
        self.timeout_seconds = timeout_seconds

    async def run(
        self,
        repository_path: str,
        command: list[str],
    ) -> dict[str, object]:
        container_name = f"acd-validation-{uuid.uuid4().hex}"

        docker_command = [
            "docker",
            "run",
            "--rm",
            "--name",
            container_name,
            "--stop-timeout=5",
            "--init",
            "--user=65534:65534",
            "--network",
            "none",
            "--memory=512m",
            "--cpus=1",
            "--pids-limit=64",
            "--cap-drop=ALL",
            "--security-opt=no-new-privileges",
            "--read-only",
            "--tmpfs",
            "/tmp:rw,noexec,nosuid,size=64m",
            "--mount",
            f"type=bind,source={repository_path},target=/workspace",
            "--workdir",
            "/workspace",
            self.image,
            *command,
        ]

        process = await asyncio.create_subprocess_exec(
            *docker_command,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )

        try:
            stdout, stderr = await asyncio.wait_for(
                process.communicate(),
                timeout=self.timeout_seconds,
            )
        except TimeoutError:
            process.kill()
            await process.wait()

            cleanup_process = await asyncio.create_subprocess_exec(
                "docker",
                "rm",
                "--force",
                container_name,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )

            await cleanup_process.communicate()

            return {
                "passed": False,
                "exit_code": None,
                "stdout": "",
                "stderr": "Sandbox execution timed out.",
            }

        return {
            "passed": process.returncode == 0,
            "exit_code": process.returncode,
            "stdout": stdout.decode(errors="replace"),
            "stderr": stderr.decode(errors="replace"),
        }
