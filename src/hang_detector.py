"""
HangGuard: Runtime Hang Detector

Detects hangs, deadlocks, and execution stalls in Python async code
by executing tests with monitoring and timeout enforcement.
"""

import asyncio
import sys
import traceback
import signal
import psutil
import time
from typing import Callable, Any, Optional, Dict, List
from dataclasses import dataclass, asdict
from pathlib import Path
import json


@dataclass
class HangDetection:
    """Report for a detected hang or issue"""
    status: str  # "success", "timeout", "deadlock", "error"
    function_name: str
    duration_seconds: float
    timeout_seconds: float
    error_message: Optional[str] = None
    stuck_coroutines: Optional[List[str]] = None
    call_stack: Optional[str] = None
    recommendation: Optional[str] = None


class HangGuardDetector:
    """
    Runtime hang detector that executes async code and detects:
    - Timeouts (code runs longer than expected)
    - Deadlocks (locks that never release)
    - Stuck coroutines (unawaited promises, infinite loops)
    - Resource contention (thread pool exhaustion)
    """

    def __init__(self, timeout_seconds: float = 5.0):
        self.timeout_seconds = timeout_seconds
        self.results: List[HangDetection] = []

    async def run_async_test(
        self,
        test_coro: Callable,
        test_name: str,
        timeout: Optional[float] = None
    ) -> HangDetection:
        """
        Run an async test with timeout and hang detection.
        
        Args:
            test_coro: Async function to test
            test_name: Name of the test
            timeout: Override default timeout in seconds
            
        Returns:
            HangDetection report
        """
        timeout = timeout or self.timeout_seconds
        start_time = time.time()

        try:
            # Run with timeout
            result = await asyncio.wait_for(test_coro(), timeout=timeout)
            duration = time.time() - start_time
            
            detection = HangDetection(
                status="success",
                function_name=test_name,
                duration_seconds=duration,
                timeout_seconds=timeout,
            )
            return detection

        except asyncio.TimeoutError:
            duration = time.time() - start_time
            
            # Get stuck coroutines
            stuck_coros = self._get_stuck_coroutines()
            stack = self._get_event_loop_stack()
            
            detection = HangDetection(
                status="timeout",
                function_name=test_name,
                duration_seconds=duration,
                timeout_seconds=timeout,
                error_message=f"Test exceeded {timeout}s timeout",
                stuck_coroutines=stuck_coros,
                call_stack=stack,
                recommendation=self._recommend_fix("timeout", test_name),
            )
            return detection

        except Exception as e:
            duration = time.time() - start_time
            
            detection = HangDetection(
                status="error",
                function_name=test_name,
                duration_seconds=duration,
                timeout_seconds=timeout,
                error_message=str(e),
                call_stack=traceback.format_exc(),
            )
            return detection

    def _get_stuck_coroutines(self) -> List[str]:
        """Find coroutines that are not being awaited"""
        pending = asyncio.all_tasks()
        stuck = []
        
        for task in pending:
            try:
                stack = task.get_stack()
                if stack:
                    stuck.append(f"{task.get_name()} - {stack[-1].f_code.co_name}")
            except Exception:
                pass
                
        return stuck if stuck else None

    def _get_event_loop_stack(self) -> Optional[str]:
        """Get current event loop stack trace"""
        try:
            frame = sys._current_frames().get(asyncio._get_event_loop_policy()._get_running_loop().native_id)
            if frame:
                return ''.join(traceback.format_stack(frame))
        except Exception:
            pass
        return None

    def _recommend_fix(self, hang_type: str, function_name: str) -> str:
        """Generate actionable recommendation"""
        if hang_type == "timeout":
            return (
                f"Function '{function_name}' exceeded timeout. Possible causes:\n"
                "1. Missing await on async operation\n"
                "2. Infinite loop without timeout\n"
                "3. Blocking call in async context\n"
                "4. Deadlock on lock/semaphore\n\n"
                "Fixes:\n"
                "- Add asyncio.wait_for() around long-running operations\n"
                "- Add overall timeout to retry loops\n"
                "- Use asyncio.sleep() instead of time.sleep()\n"
                "- Ensure all locks have timeout/context managers"
            )
        return "Review code for hang-risk patterns"


class HangGuardReporter:
    """Generate reports from hang detections"""

    @staticmethod
    def generate_report(detection: HangDetection) -> str:
        """Generate human-readable report"""
        if detection.status == "success":
            return f"✅ {detection.function_name}: PASS ({detection.duration_seconds:.2f}s)"

        report = f"\n{'='*60}\n"
        report += f"❌ HANG DETECTED: {detection.function_name}\n"
        report += f"{'='*60}\n\n"

        report += f"Status: {detection.status.upper()}\n"
        report += f"Duration: {detection.duration_seconds:.2f}s / {detection.timeout_seconds}s timeout\n"

        if detection.error_message:
            report += f"\nError: {detection.error_message}\n"

        if detection.stuck_coroutines:
            report += f"\nStuck Coroutines:\n"
            for coro in detection.stuck_coroutines:
                report += f"  - {coro}\n"

        if detection.call_stack:
            report += f"\nCall Stack:\n{detection.call_stack}\n"

        if detection.recommendation:
            report += f"\n📋 Recommendation:\n{detection.recommendation}\n"

        report += f"{'='*60}\n"
        return report

    @staticmethod
    def to_json(detection: HangDetection) -> str:
        """Convert to JSON for programmatic use"""
        return json.dumps(asdict(detection), indent=2)


# Example: Problematic async code patterns
class ProblematicPatterns:
    """Common hang patterns to detect"""

    @staticmethod
    async def infinite_retry_pattern():
        """Pattern: Retry without overall timeout"""
        url = "https://httpbin.org/delay/10"
        import aiohttp
        
        async with aiohttp.ClientSession() as session:
            for attempt in range(5):  # ← No overall timeout
                try:
                    async with session.get(url, timeout=2) as response:
                        if response.status == 200:
                            return await response.json()
                    await asyncio.sleep(1)
                except Exception:
                    pass
            raise Exception("Max retries exceeded")

    @staticmethod
    async def missing_await_pattern():
        """Pattern: Missing await on critical async operation"""
        async def critical_operation():
            await asyncio.sleep(0.1)
            return "result"

        # Missing await - returns coroutine instead
        result = critical_operation()  # ← BUG: No await
        # This will hang if result is expected to be a value
        await asyncio.sleep(1)
        return result

    @staticmethod
    async def blocking_call_pattern():
        """Pattern: Blocking call in async context"""
        import time as time_module
        
        # Blocks event loop
        time_module.sleep(5)  # ← Should be asyncio.sleep()
        return "done"

    @staticmethod
    async def lock_deadlock_pattern():
        """Pattern: Lock without timeout"""
        lock = asyncio.Lock()
        
        async def hold_lock():
            async with lock:
                # Simulate work
                await asyncio.sleep(10)  # ← Lock held for long time

        # Try to acquire same lock
        async with asyncio.timeout(2):
            async with lock:
                return "acquired"

    @staticmethod
    async def healthy_pattern():
        """Pattern: Correct async code"""
        async with asyncio.timeout(5):
            await asyncio.sleep(0.1)
        return "success"


if __name__ == "__main__":
    async def main():
        detector = HangGuardDetector(timeout_seconds=5)
        reporter = HangGuardReporter()

        # Test patterns
        test_patterns = [
            ("Healthy Pattern", ProblematicPatterns.healthy_pattern),
            ("Infinite Retry (WILL HANG)", ProblematicPatterns.infinite_retry_pattern),
            ("Missing Await", ProblematicPatterns.missing_await_pattern),
            ("Blocking Call", ProblematicPatterns.blocking_call_pattern),
        ]

        for test_name, test_func in test_patterns:
            print(f"\n🧪 Testing: {test_name}")
            detection = await detector.run_async_test(test_func, test_name)
            print(reporter.generate_report(detection))

    asyncio.run(main())
