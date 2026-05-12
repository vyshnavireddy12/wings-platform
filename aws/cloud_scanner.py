import boto3
import datetime
from aws.aws_auth import get_sandbox_session

def get_live_ec2_data() -> dict:
    session = get_sandbox_session()
    # Force Boto3 to look in Mumbai where your resources actually live!
    ec2 = session.client('ec2', region_name='ap-south-1')
    try:
        res = ec2.describe_instances()
        instances = []
        print(f"[DEBUG] Raw EC2 Reservations count: {len(res.get('Reservations', []))}")
        for r in res.get('Reservations', []):
            for i in r.get('Instances', []):
                print(f"[DEBUG] Found instance: {i.get('InstanceId')} in state {i.get('State', {}).get('Name')}")
                instances.append({
                    "InstanceId": i.get("InstanceId"),
                    "InstanceType": i.get("InstanceType"),
                    "State": {"Name": i.get("State", {}).get("Name")},
                    "metrics": {
                        "cpu_utilization": i.get("CpuUtilization", 0),
                        "days_under_threshold": 0
                    }
                })
        # If the sandbox is entirely empty, just report zero resources found.
        if not instances:
            print("[AWS SCANNER] No EC2 instances found.")
        else:
            print(f"[AWS SCANNER] Successfully fetched {len(instances)} live EC2 instances.")
        return {"Reservations": [{"Instances": instances}]}
    except Exception as e:
        print(f"[AWS SCANNER] EC2 describe_instances failed: {e}")
        return {"Reservations": []}

def get_live_ebs_data() -> dict:
    session = get_sandbox_session()
    ec2 = session.client('ec2', region_name='ap-south-1')
    try:
        res = ec2.describe_volumes()
        volumes = []
        for v in res.get('Volumes', []):
            volumes.append({
                "VolumeId": v.get("VolumeId"),
                "State": v.get("State"),
                "Size": v.get("Size"),
                "VolumeType": v.get("VolumeType"),
                "days_detached": 0
            })
        if not volumes:
            print("[AWS SCANNER] No EBS volumes found.")
        else:
            print(f"[AWS SCANNER] Successfully fetched {len(volumes)} live EBS volumes.")
        return {"Volumes": volumes}
    except Exception as e:
        print(f"[AWS SCANNER] EBS describe_volumes failed: {e}")
        return {"Volumes": []}

from concurrent.futures import ThreadPoolExecutor

def get_live_s3_data() -> dict:
    session = get_sandbox_session()
    s3 = session.client('s3')
    try:
        res = s3.list_buckets()
        buckets = []
        
        def fetch_bucket_config(bucket):
            name = bucket.get('Name')
            try:
                pab = s3.get_public_access_block(Bucket=name)
                conf = pab.get('PublicAccessBlockConfiguration', {})
                disabled = conf.get('BlockPublicAcls') and conf.get('RestrictPublicBuckets')
            except Exception:
                disabled = False
            return {
                "Name": name,
                "Tags": [],
                "PublicAccessBlockEnabled": disabled
            }

        with ThreadPoolExecutor(max_workers=10) as executor:
            buckets = list(executor.map(fetch_bucket_config, res.get('Buckets', [])))

        if not buckets:
            print("[AWS SCANNER] No S3 buckets found.")
        else:
            print(f"[AWS SCANNER] Successfully fetched {len(buckets)} live S3 buckets (Parallel).")
        return {"Buckets": buckets}
    except Exception as e:
        print(f"[AWS SCANNER] S3 list_buckets failed: {e}")
        return {"Buckets": []}

def get_live_iam_data() -> dict:
    session = get_sandbox_session()
    iam = session.client('iam')
    try:
        users_res = iam.list_users()
        users = []
        
        def fetch_user_keys(user):
            username = user.get('UserName')
            try:
                keys_res = iam.list_access_keys(UserName=username)
                keys = []
                for k in keys_res.get('AccessKeyMetadata', []):
                    create_date = k.get('CreateDate')
                    age = (datetime.datetime.now(datetime.timezone.utc) - create_date).days
                    keys.append({
                        "AccessKeyId": k.get('AccessKeyId'),
                        "Status": k.get('Status'),
                        "AgeDays": age
                    })
                return {"UserName": username, "AccessKeys": keys}
            except Exception:
                return {"UserName": username, "AccessKeys": []}

        with ThreadPoolExecutor(max_workers=10) as executor:
            users = list(executor.map(fetch_user_keys, users_res.get('Users', [])))

        if not users:
            print("[AWS SCANNER] No IAM users found.")
        else:
            print(f"[AWS SCANNER] Successfully fetched {len(users)} live IAM users (Parallel).")
        return {"Users": users}
    except Exception as e:
        print(f"[AWS SCANNER] IAM list_users failed: {e}")
        return {"Users": []}

def get_live_timeseries_data() -> dict:
    session = get_sandbox_session()
    cw = session.client('cloudwatch')
    ec2 = session.client('ec2')
    try:
        # Get one instance to fetch metrics for
        instances = ec2.describe_instances()
        target_instance = None
        for r in instances.get('Reservations', []):
            for i in r.get('Instances', []):
                if i.get('State', {}).get('Name') == 'running':
                    target_instance = i.get('InstanceId')
                    break
            if target_instance: break
            
        if not target_instance:
            return {}

        # Fetch real CloudWatch data
        end = datetime.datetime.now()
        start = end - datetime.timedelta(days=1) # 24h for detailed view
        
        res = cw.get_metric_data(
            MetricDataQueries=[
                {
                    'Id': 'cpu',
                    'MetricStat': {
                        'Metric': {
                            'Namespace': 'AWS/EC2',
                            'MetricName': 'CPUUtilization',
                            'Dimensions': [{'Name': 'InstanceId', 'Value': target_instance}]
                        },
                        'Period': 3600,
                        'Stat': 'Average'
                    }
                }
            ],
            StartTime=start,
            EndTime=end
        )
        
        # Map to the format the math engine expects: {resource_id: {baseline: {...}, live_ticks: {...}}}
        # We split the 24h data into a 'baseline' (first half) and 'live_ticks' (second half)
        results = res.get('MetricDataResults', [])[0]
        values = results.get('Values', [])
        
        if len(values) < 4:
            return {}
            
        mid = len(values) // 2
        return {
            target_instance: {
                "baseline": {
                    "cpu_utilization": values[:mid],
                    "network_out": [0] * mid # Network usually requires separate calls
                },
                "live_ticks": {
                    "cpu_utilization": values[mid:],
                    "network_out": [0] * (len(values) - mid)
                }
            }
        }
    except Exception as e:
        print(f"CloudWatch get_metric_data failed: {e}")
        return {}

def get_live_cost_data() -> list:
    session = get_sandbox_session()
    ce = session.client('ce')
    try:
        # Fetch last 4 months of monthly spend
        # Note: Cost Explorer requires a specific time range
        now = datetime.datetime.now()
        end_date = now.strftime('%Y-%m-01')
        start_date = (now - datetime.timedelta(days=120)).strftime('%Y-%m-01')
        
        res = ce.get_cost_and_usage(
            TimePeriod={'Start': start_date, 'End': end_date},
            Granularity='MONTHLY',
            Metrics=['UnblendedCost']
        )
        
        history = []
        for r in res.get('ResultsByTime', []):
            month_start = r.get('TimePeriod', {}).get('Start', '')
            dt = datetime.datetime.strptime(month_start, '%Y-%m-%d')
            month_name = dt.strftime('%b')
            
            cost = float(r.get('Total', {}).get('UnblendedCost', {}).get('Amount', 0))
            history.append({
                "month": month_name,
                "spend": round(cost, 2),
                "savings": 0 
            })
        print(f"[AWS SCANNER] Successfully fetched {len(history)} months of cost data.")
        return history
    except Exception as e:
        print(f"[AWS SCANNER] Cost Explorer failed: {e}")
        return []
def get_live_system_events() -> list:
    session = get_sandbox_session()
    ct = session.client('cloudtrail')
    try:
        # Fetch last 15 minutes of events
        end = datetime.datetime.now()
        start = end - datetime.timedelta(minutes=15)
        
        res = ct.lookup_events(
            StartTime=start,
            EndTime=end,
            MaxResults=20
        )
        
        events = []
        for e in res.get('Events', []):
            events.append({
                "EventId": e.get("EventId"),
                "EventName": e.get("EventName"),
                "EventTime": e.get("EventTime").isoformat(),
                "Username": e.get("Username"),
                "Resources": [r.get("ResourceName") for r in e.get("Resources", [])]
            })
        print(f"[AWS SCANNER] Successfully fetched {len(events)} live system events.")
        return events
    except Exception as e:
        print(f"[AWS SCANNER] CloudTrail lookup_events failed: {e}")
        return []
def get_live_rds_data() -> dict:
    session = get_sandbox_session()
    rds = session.client('rds')
    try:
        res = rds.describe_db_instances()
        instances = []
        for db in res.get('DBInstances', []):
            instances.append({
                "DBInstanceIdentifier": db.get("DBInstanceIdentifier"),
                "DBInstanceClass": db.get("DBInstanceClass"),
                "Engine": db.get("Engine"),
                "DBInstanceStatus": db.get("DBInstanceStatus")
            })
        print(f"[AWS SCANNER] Successfully fetched {len(instances)} live RDS instances.")
        return {"DBInstances": instances}
    except Exception as e:
        print(f"[AWS SCANNER] RDS describe_db_instances failed: {e}")
        return {"DBInstances": []}

def get_live_lb_data() -> dict:
    session = get_sandbox_session()
    elbv2 = session.client('elbv2')
    try:
        res = elbv2.describe_load_balancers()
        lbs = []
        for lb in res.get('LoadBalancers', []):
            lbs.append({
                "LoadBalancerName": lb.get("LoadBalancerName"),
                "Type": lb.get("Type"),
                "State": lb.get("State", {}).get("Code")
            })
        print(f"[AWS SCANNER] Successfully fetched {len(lbs)} live Load Balancers.")
        return {"LoadBalancers": lbs}
    except Exception as e:
        print(f"[AWS SCANNER] ELB describe_load_balancers failed: {e}")
        return {"LoadBalancers": []}

def get_live_sg_data() -> dict:
    session = get_sandbox_session()
    ec2 = session.client('ec2', region_name='ap-south-1')
    try:
        res = ec2.describe_security_groups()
        groups = []
        for sg in res.get('SecurityGroups', []):
            groups.append({
                "GroupId": sg.get("GroupId"),
                "GroupName": sg.get("GroupName"),
                "IpPermissions": sg.get("IpPermissions", [])
            })
        print(f"[AWS SCANNER] Successfully fetched {len(groups)} live Security Groups.")
        return {"SecurityGroups": groups}
    except Exception as e:
        print(f"[AWS SCANNER] Security Group describe failed: {e}")
        return {"SecurityGroups": []}
