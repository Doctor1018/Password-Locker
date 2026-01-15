"""
Behavior Analysis Module
AI-based monitoring of access patterns to detect suspicious behavior.
Uses rule-based ML and statistical analysis to identify anomalies.
"""

import os
import json
from pathlib import Path
from datetime import datetime, timedelta
from collections import defaultdict
import statistics


class BehaviorAnalyzer:
    """Monitors and analyzes user behavior to detect suspicious activity."""
    
    # Security thresholds
    MAX_FAILED_ATTEMPTS = 3  # Max failed attempts before lockout
    LOCKOUT_DURATION_MINUTES = 15  # How long to lock out
    UNUSUAL_HOUR_START = 2  # 2 AM
    UNUSUAL_HOUR_END = 6    # 6 AM
    RAPID_ATTEMPT_THRESHOLD = 5  # Attempts within this many seconds is suspicious
    
    def __init__(self, logs_path=None):
        """
        Initialize the behavior analyzer.
        
        Args:
            logs_path: Path to logs directory. If None, uses default vault location.
        """
        if logs_path is None:
            self.logs_path = Path.cwd() / ".vault" / "logs"
        else:
            self.logs_path = Path(logs_path)
        
        self.access_log = self.logs_path / "access.log"
        self.behavior_log = self.logs_path / "behavior.log"
        self.lockout_file = self.logs_path / "lockout.json"
        
        # Ensure logs directory exists
        self.logs_path.mkdir(parents=True, exist_ok=True)
    
    def is_locked_out(self):
        """
        Check if the system is currently locked out.
        
        Returns:
            tuple: (is_locked, remaining_minutes) - Whether locked and time remaining.
        """
        try:
            if not self.lockout_file.exists():
                return False, 0
            
            with open(self.lockout_file, 'r') as f:
                lockout_data = json.load(f)
            
            lockout_time = datetime.fromisoformat(lockout_data['lockout_time'])
            lockout_until = lockout_time + timedelta(minutes=self.LOCKOUT_DURATION_MINUTES)
            
            # Check if still locked out
            if datetime.now() < lockout_until:
                remaining = (lockout_until - datetime.now()).total_seconds() / 60
                return True, int(remaining) + 1
            else:
                # Lockout expired, remove the file
                self.lockout_file.unlink()
                return False, 0
                
        except Exception as e:
            print(f"Error checking lockout status: {e}")
            return False, 0
    
    def trigger_lockout(self, reason="Multiple failed attempts"):
        """
        Trigger a security lockout.
        
        Args:
            reason: Reason for the lockout.
        """
        try:
            lockout_data = {
                'lockout_time': datetime.now().isoformat(),
                'reason': reason,
                'duration_minutes': self.LOCKOUT_DURATION_MINUTES
            }
            
            with open(self.lockout_file, 'w') as f:
                json.dump(lockout_data, f, indent=2)
            
            self.log_behavior("LOCKOUT_TRIGGERED", {
                'reason': reason,
                'duration': self.LOCKOUT_DURATION_MINUTES
            })
            
            print(f"🚨 SECURITY LOCKOUT: {reason}")
            print(f"System locked for {self.LOCKOUT_DURATION_MINUTES} minutes.")
            
        except Exception as e:
            print(f"Error triggering lockout: {e}")
    
    def log_behavior(self, event_type, details=None):
        """
        Log a behavioral event.
        
        Args:
            event_type: Type of event (e.g., "SUSPICIOUS_PATTERN", "LOCKOUT").
            details: Optional dictionary of additional details.
        """
        try:
            if details is None:
                details = {}
            
            log_entry = {
                'timestamp': datetime.now().isoformat(),
                'event_type': event_type,
                'details': details
            }
            
            with open(self.behavior_log, 'a') as f:
                f.write(json.dumps(log_entry) + '\n')
                
        except Exception as e:
            print(f"Error logging behavior: {e}")
    
    def get_recent_access_logs(self, hours=24):
        """
        Get access logs from the last N hours.
        
        Args:
            hours: Number of hours to look back.
        
        Returns:
            list: List of access log entries.
        """
        try:
            if not self.access_log.exists():
                return []
            
            cutoff_time = datetime.now() - timedelta(hours=hours)
            recent_logs = []
            
            with open(self.access_log, 'r') as f:
                for line in f:
                    try:
                        entry = json.loads(line.strip())
                        entry_time = datetime.fromisoformat(entry['timestamp'])
                        if entry_time > cutoff_time:
                            recent_logs.append(entry)
                    except (json.JSONDecodeError, KeyError):
                        continue
            
            return recent_logs
            
        except Exception as e:
            print(f"Error reading access logs: {e}")
            return []
    
    def detect_rapid_attempts(self, threshold_seconds=None):
        """
        Detect rapid login attempts (potential brute force).
        
        Args:
            threshold_seconds: Time threshold for rapid attempts.
        
        Returns:
            bool: True if rapid attempts detected.
        """
        if threshold_seconds is None:
            threshold_seconds = self.RAPID_ATTEMPT_THRESHOLD
        
        try:
            recent_logs = self.get_recent_access_logs(hours=1)
            
            # Filter for login attempts
            login_attempts = [
                log for log in recent_logs 
                if log.get('action') == 'LOGIN'
            ]
            
            if len(login_attempts) < 2:
                return False
            
            # Check time between consecutive attempts
            for i in range(len(login_attempts) - 1):
                time1 = datetime.fromisoformat(login_attempts[i]['timestamp'])
                time2 = datetime.fromisoformat(login_attempts[i + 1]['timestamp'])
                
                time_diff = (time2 - time1).total_seconds()
                
                if time_diff <= threshold_seconds:
                    self.log_behavior("RAPID_ATTEMPTS", {
                        'time_diff_seconds': time_diff,
                        'threshold': threshold_seconds
                    })
                    return True
            
            return False
            
        except Exception as e:
            print(f"Error detecting rapid attempts: {e}")
            return False
    
    def detect_unusual_access_time(self):
        """
        Detect access attempts at unusual hours (e.g., 2-6 AM).
        
        Returns:
            bool: True if current time is unusual.
        """
        current_hour = datetime.now().hour
        
        if self.UNUSUAL_HOUR_START <= current_hour < self.UNUSUAL_HOUR_END:
            self.log_behavior("UNUSUAL_ACCESS_TIME", {
                'hour': current_hour,
                'unusual_range': f"{self.UNUSUAL_HOUR_START}-{self.UNUSUAL_HOUR_END}"
            })
            return True
        
        return False
    
    def count_recent_failed_attempts(self, minutes=5):
        """
        Count failed login attempts in the last N minutes.
        
        Args:
            minutes: Time window to check.
        
        Returns:
            int: Number of failed attempts.
        """
        try:
            cutoff_time = datetime.now() - timedelta(minutes=minutes)
            recent_logs = self.get_recent_access_logs(hours=1)
            
            failed_count = 0
            for log in recent_logs:
                if log.get('action') == 'LOGIN' and not log.get('success'):
                    log_time = datetime.fromisoformat(log['timestamp'])
                    if log_time > cutoff_time:
                        failed_count += 1
            
            return failed_count
            
        except Exception as e:
            print(f"Error counting failed attempts: {e}")
            return 0
    
    def analyze_access_pattern(self):
        """
        Analyze overall access patterns for anomalies.
        
        Returns:
            dict: Analysis results with risk score and details.
        """
        analysis = {
            'risk_score': 0,
            'risk_level': 'LOW',
            'flags': [],
            'timestamp': datetime.now().isoformat()
        }
        
        try:
            # Check for failed attempts
            failed_attempts = self.count_recent_failed_attempts(minutes=5)
            if failed_attempts >= self.MAX_FAILED_ATTEMPTS:
                analysis['risk_score'] += 50
                analysis['flags'].append(f"Multiple failed attempts ({failed_attempts})")
            
            # Check for rapid attempts
            if self.detect_rapid_attempts():
                analysis['risk_score'] += 30
                analysis['flags'].append("Rapid login attempts detected")
            
            # Check for unusual time
            if self.detect_unusual_access_time():
                analysis['risk_score'] += 20
                analysis['flags'].append("Access at unusual hour")
            
            # Calculate recent login frequency
            recent_logs = self.get_recent_access_logs(hours=1)
            login_count = sum(1 for log in recent_logs if log.get('action') == 'LOGIN')
            
            if login_count > 10:
                analysis['risk_score'] += 25
                analysis['flags'].append(f"High login frequency ({login_count} in 1 hour)")
            
            # Determine risk level
            if analysis['risk_score'] >= 70:
                analysis['risk_level'] = 'CRITICAL'
            elif analysis['risk_score'] >= 40:
                analysis['risk_level'] = 'HIGH'
            elif analysis['risk_score'] >= 20:
                analysis['risk_level'] = 'MEDIUM'
            
            # Log the analysis
            self.log_behavior("PATTERN_ANALYSIS", analysis)
            
            return analysis
            
        except Exception as e:
            print(f"Error analyzing access pattern: {e}")
            return analysis
    
    def should_allow_access(self):
        """
        Determine if access should be allowed based on behavior analysis.
        
        Returns:
            tuple: (allow_access, reason) - Whether to allow and reason if denied.
        """
        # Check if already locked out
        is_locked, remaining_mins = self.is_locked_out()
        if is_locked:
            return False, f"System locked for {remaining_mins} more minutes"
        
        # Analyze current pattern
        analysis = self.analyze_access_pattern()
        
        # Trigger lockout if risk is critical
        if analysis['risk_level'] == 'CRITICAL':
            reason = "Suspicious behavior: " + ", ".join(analysis['flags'])
            self.trigger_lockout(reason)
            return False, reason
        
        # Warn on high risk
        if analysis['risk_level'] == 'HIGH':
            print(f"⚠️ WARNING: High security risk detected!")
            for flag in analysis['flags']:
                print(f"  - {flag}")
        
        return True, "Access allowed"
    
    def get_behavior_summary(self, days=7):
        """
        Get a summary of behavior patterns over the last N days.
        
        Args:
            days: Number of days to analyze.
        
        Returns:
            dict: Summary statistics.
        """
        try:
            recent_logs = self.get_recent_access_logs(hours=days * 24)
            
            summary = {
                'total_accesses': len(recent_logs),
                'successful_logins': 0,
                'failed_logins': 0,
                'lockouts': 0,
                'unusual_time_accesses': 0,
                'days_analyzed': days
            }
            
            for log in recent_logs:
                action = log.get('action')
                if action == 'LOGIN':
                    if log.get('success'):
                        summary['successful_logins'] += 1
                    else:
                        summary['failed_logins'] += 1
            
            # Count behavior events
            if self.behavior_log.exists():
                with open(self.behavior_log, 'r') as f:
                    for line in f:
                        try:
                            entry = json.loads(line.strip())
                            if entry.get('event_type') == 'LOCKOUT_TRIGGERED':
                                summary['lockouts'] += 1
                            elif entry.get('event_type') == 'UNUSUAL_ACCESS_TIME':
                                summary['unusual_time_accesses'] += 1
                        except json.JSONDecodeError:
                            continue
            
            return summary
            
        except Exception as e:
            print(f"Error generating behavior summary: {e}")
            return {}


# Example usage
if __name__ == "__main__":
    # Create behavior analyzer
    analyzer = BehaviorAnalyzer()
    
    # Check if locked out
    is_locked, remaining = analyzer.is_locked_out()
    if is_locked:
        print(f"🔒 System is locked for {remaining} more minutes")
    else:
        print("✅ System is not locked")
    
    # Analyze current access pattern
    print("\n📊 Analyzing access patterns...")
    analysis = analyzer.analyze_access_pattern()
    print(f"Risk Level: {analysis['risk_level']}")
    print(f"Risk Score: {analysis['risk_score']}")
    if analysis['flags']:
        print("Flags:")
        for flag in analysis['flags']:
            print(f"  - {flag}")
    
    # Check if access should be allowed
    print("\n🔐 Checking access permission...")
    allow, reason = analyzer.should_allow_access()
    if allow:
        print(f"✅ {reason}")
    else:
        print(f"❌ {reason}")
    
    # Get behavior summary
    print("\n📈 Behavior Summary (Last 7 days):")
    summary = analyzer.get_behavior_summary()
    for key, value in summary.items():
        print(f"  {key}: {value}")
