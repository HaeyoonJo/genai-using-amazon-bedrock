# Copyright 2024 Amazon.com and its affiliates; all rights reserved.
# This file is AWS Content and may not be duplicated or distributed without permission
"""
Creates (or deletes) the Amazon Bedrock Managed Knowledge Base used by the
restaurant assistant agent.

A managed knowledge base needs no vector store, embedding model, or index. The
only thing outside Bedrock is the service role that lets the knowledge base read
the S3 data source. Participants cannot create IAM policies in the workshop
account, so that role is pre-provisioned by the workshop stack
(workshop-content/static/cfn/labs/knowledgebases_and_rag.yaml) and read from SSM.

Usage:
    python knowledge_base.py --mode create
    python knowledge_base.py --mode delete
"""
import argparse
import os
import pprint
import time

import boto3
import yaml
from botocore.exceptions import ClientError

pp = pprint.PrettyPrinter(indent=2)

KB_ROLE_PARAMETER = "/bootcamp/knowledge-base/role-arn"
TAGS = {"app": "pace_bootcamp"}
TAGS_KV = [{"Key": k, "Value": v} for k, v in TAGS.items()]


def read_yaml_file(file_path: str):
    with open(file_path, "r") as file:
        return yaml.safe_load(file)


def wait_until(check, description: str, interval: int = 10, timeout: int = 1800):
    """Poll `check` until it returns True; raise on timeout."""
    print(f"Waiting for {description}", end="", flush=True)
    waited = 0
    while not check():
        if waited >= timeout:
            raise TimeoutError(f"Timed out waiting for {description}")
        print(".", end="", flush=True)
        time.sleep(interval)
        waited += interval
    print(" done")


class KnowledgeBasesForAmazonBedrock:
    """Create, fill, and delete a managed knowledge base with an S3 data source."""

    def __init__(self):
        session = boto3.session.Session()
        self.region_name = session.region_name or os.environ.get("AWS_REGION", "us-east-1")
        self.account_number = session.client("sts", region_name=self.region_name).get_caller_identity()["Account"]
        self.bedrock_agent_client = session.client("bedrock-agent", region_name=self.region_name)
        self.s3_client = session.client("s3", region_name=self.region_name)
        self.ssm_client = session.client("ssm", region_name=self.region_name)
        self.data_bucket_name = None

    # ------------------------------------------------------------------ lookups
    def find_knowledge_base(self, kb_name: str):
        paginator = self.bedrock_agent_client.get_paginator("list_knowledge_bases")
        for page in paginator.paginate():
            for kb in page["knowledgeBaseSummaries"]:
                if kb["name"] == kb_name:
                    return kb["knowledgeBaseId"]
        return None

    def find_data_source(self, kb_id: str):
        for ds in self.bedrock_agent_client.list_data_sources(knowledgeBaseId=kb_id)["dataSourceSummaries"]:
            return ds["dataSourceId"]
        return None

    def kb_role_arn(self) -> str:
        try:
            return self.ssm_client.get_parameter(Name=KB_ROLE_PARAMETER)["Parameter"]["Value"]
        except self.ssm_client.exceptions.ParameterNotFound:
            raise RuntimeError(
                f"SSM parameter {KB_ROLE_PARAMETER} not found. The lab stack "
                "workshop-content/static/cfn/labs/knowledgebases_and_rag.yaml is not deployed in this account."
            )

    def bucket_name_for(self, kb_name: str) -> str:
        # The pre-provisioned role may only read buckets named bedrock-kb-<account>-*
        return f"bedrock-kb-{self.account_number}-{kb_name}"

    # ------------------------------------------------------------------ create
    def create_or_retrieve_knowledge_base(self, kb_name: str, kb_description: str = None):
        """Return (kb_id, ds_id), creating the knowledge base if it does not exist."""
        kb_id = self.find_knowledge_base(kb_name)
        if kb_id:
            ds_id = self.find_data_source(kb_id)
            self.data_bucket_name = self.bucket_name_for(kb_name)
            print(f"Knowledge Base {kb_name} already exists: {kb_id} (data source {ds_id})")
            return kb_id, ds_id

        self.data_bucket_name = self.bucket_name_for(kb_name)
        print(f"Step 1 - Creating or retrieving S3 bucket {self.data_bucket_name}")
        self.create_s3_bucket(self.data_bucket_name)

        print(f"Step 2 - Creating managed Knowledge Base {kb_name}")
        kb = self.bedrock_agent_client.create_knowledge_base(
            name=kb_name,
            description=kb_description or kb_name,
            roleArn=self.kb_role_arn(),
            knowledgeBaseConfiguration={
                "type": "MANAGED",
                "managedKnowledgeBaseConfiguration": {"embeddingModelType": "MANAGED"},
            },
            tags=TAGS,
        )["knowledgeBase"]
        kb_id = kb["knowledgeBaseId"]

        def kb_active():
            status = self.bedrock_agent_client.get_knowledge_base(knowledgeBaseId=kb_id)["knowledgeBase"]["status"]
            if status == "FAILED":
                raise RuntimeError(f"Knowledge base {kb_id} failed to create")
            return status == "ACTIVE"

        wait_until(kb_active, f"knowledge base {kb_id} to become ACTIVE")

        print("Step 3 - Connecting the S3 data source")
        ds = self.bedrock_agent_client.create_data_source(
            knowledgeBaseId=kb_id,
            name=f"{kb_name}-s3",
            description=f"Documents for {kb_name}",
            dataSourceConfiguration={
                "type": "MANAGED_KNOWLEDGE_BASE_CONNECTOR",
                "managedKnowledgeBaseConnectorConfiguration": {
                    "connectorParameters": {
                        "type": "S3",
                        "version": "1",
                        "connectionConfiguration": {
                            "bucketName": self.data_bucket_name,
                            "bucketOwnerAccountId": self.account_number,
                        },
                    },
                },
            },
        )["dataSource"]
        ds_id = ds["dataSourceId"]

        def ds_available():
            d = self.bedrock_agent_client.get_data_source(knowledgeBaseId=kb_id, dataSourceId=ds_id)["dataSource"]
            if d["status"] == "FAILED":
                raise RuntimeError(f"Data source failed: {d.get('failureReasons')}")
            return d["status"] == "AVAILABLE"

        wait_until(ds_available, f"data source {ds_id} to become AVAILABLE")
        return kb_id, ds_id

    def create_s3_bucket(self, bucket_name: str):
        self.data_bucket_name = bucket_name
        try:
            self.s3_client.head_bucket(Bucket=bucket_name)
            print(f"Bucket {bucket_name} already exists - retrieving it!")
        except ClientError:
            print(f"Creating bucket {bucket_name}")
            if self.region_name == "us-east-1":
                self.s3_client.create_bucket(Bucket=bucket_name)
            else:
                self.s3_client.create_bucket(
                    Bucket=bucket_name,
                    CreateBucketConfiguration={"LocationConstraint": self.region_name},
                )
            self.s3_client.put_bucket_tagging(Bucket=bucket_name, Tagging={"TagSet": TAGS_KV})

    def upload_directory(self, s3_path: str, bucket_name: str):
        for root, _, files in os.walk(s3_path):
            for file in files:
                file_to_upload = os.path.join(root, file)
                print(f"uploading file {file_to_upload} to {bucket_name}")
                self.s3_client.upload_file(file_to_upload, bucket_name, file)

    def get_data_bucket_name(self):
        return self.data_bucket_name

    def synchronize_data(self, kb_id: str, ds_id: str):
        """Start an ingestion job and wait for it to finish."""
        job = self.bedrock_agent_client.start_ingestion_job(knowledgeBaseId=kb_id, dataSourceId=ds_id)["ingestionJob"]

        def finished():
            nonlocal job
            job = self.bedrock_agent_client.get_ingestion_job(
                knowledgeBaseId=kb_id, dataSourceId=ds_id, ingestionJobId=job["ingestionJobId"]
            )["ingestionJob"]
            if job["status"] in ("FAILED", "STOPPED"):
                raise RuntimeError(f"Ingestion {job['status']}: {job.get('failureReasons')}")
            return job["status"] == "COMPLETE"

        wait_until(finished, f"ingestion job {job['ingestionJobId']}", interval=5)
        pp.pprint(job["statistics"])

    def get_kb(self, kb_id: str):
        return self.bedrock_agent_client.get_knowledge_base(knowledgeBaseId=kb_id)

    # ------------------------------------------------------------------ delete
    def delete_kb(self, kb_name: str, delete_s3_bucket: bool = True):
        kb_id = self.find_knowledge_base(kb_name)
        if kb_id is None:
            print(f"Knowledge Base {kb_name} not found, nothing to delete")
        else:
            for ds in self.bedrock_agent_client.list_data_sources(knowledgeBaseId=kb_id)["dataSourceSummaries"]:
                self.bedrock_agent_client.delete_data_source(knowledgeBaseId=kb_id, dataSourceId=ds["dataSourceId"])
                print(f"Data Source {ds['dataSourceId']} deleted")
            self.bedrock_agent_client.delete_knowledge_base(knowledgeBaseId=kb_id)
            print(f"Knowledge Base {kb_id} deleted")

        if delete_s3_bucket:
            bucket_name = self.bucket_name_for(kb_name)
            try:
                paginator = self.s3_client.get_paginator("list_objects_v2")
                for page in paginator.paginate(Bucket=bucket_name):
                    objects = [{"Key": o["Key"]} for o in page.get("Contents", [])]
                    if objects:
                        self.s3_client.delete_objects(Bucket=bucket_name, Delete={"Objects": objects})
                self.s3_client.delete_bucket(Bucket=bucket_name)
                print(f"Bucket {bucket_name} deleted")
            except ClientError as e:
                if e.response["Error"]["Code"] in ("NoSuchBucket", "404"):
                    print(f"Bucket {bucket_name} not found, nothing to delete")
                else:
                    raise


if __name__ == "__main__":
    kb = KnowledgeBasesForAmazonBedrock()
    smm_client = boto3.client("ssm")
    current_dir = os.path.dirname(os.path.abspath(__file__))
    data = read_yaml_file(f"{current_dir}/prereqs_config.yaml")

    parser = argparse.ArgumentParser(description="Knowledge Base handler")
    parser.add_argument("--mode", required=True, choices=["create", "delete"], help="create or delete")
    args = parser.parse_args()

    print(data)
    if args.mode == "create":
        kb_id, ds_id = kb.create_or_retrieve_knowledge_base(
            data["knowledge_base_name"], data["knowledge_base_description"]
        )
        print(f"Knowledge Base ID: {kb_id}")
        print(f"Data Source ID: {ds_id}")
        kb.upload_directory(f'{current_dir}/{data["kb_files_path"]}', kb.get_data_bucket_name())
        kb.synchronize_data(kb_id, ds_id)
        smm_client.put_parameter(
            Name=f"{data['knowledge_base_name']}-kb-id",
            Description=f"{data['knowledge_base_name']} kb id",
            Value=kb_id,
            Type="String",
            Overwrite=True,
        )

    if args.mode == "delete":
        kb.delete_kb(data["knowledge_base_name"])
        try:
            smm_client.delete_parameter(Name=f"{data['knowledge_base_name']}-kb-id")
        except smm_client.exceptions.ParameterNotFound:
            pass
