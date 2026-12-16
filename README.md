<p align="center">
  <img src="./assets/aldera-logo.svg" width="350px" alt="Aldera Logo">
</p>

# AWS Consulting Access Roles

Client-controlled AWS IAM role templates for consulting engagements.

This repository contains example AWS CloudFormation templates and Terraform configurations for creating dedicated IAM roles that allow Aldera Cloud Architecture Inc. to access client-owned AWS environments when performing authorized consulting work.

The templates are organized by engagement type and are intended to provide a transparent, reviewable, and repeatable approach to granting temporary access to AWS resources.

Clients retain ownership and control of their AWS accounts. They can inspect the templates, review the permissions being requested, deploy the appropriate role, and revoke access when the engagement is complete.

**Website:** [https://aldera.io](https://aldera.io)

---

## Table of Contents

- [Overview](#overview)
- [How Access Works](#how-access-works)
- [Repository Structure](#repository-structure)
- [Available Engagement Templates](#available-engagement-templates)
- [Choosing a Deployment Method](#choosing-a-deployment-method)
- [Security Principles](#security-principles)
- [Before Deploying a Template](#before-deploying-a-template)
- [Revoking Access](#revoking-access)
- [Permissions and Scope](#permissions-and-scope)
- [Validation and Testing](#validation-and-testing)
- [Security Issues](#security-issues)
- [Disclaimer](#disclaimer)
- [License](#license)

## Overview

When engaging an external cloud consultant, businesses need a way to grant access to their AWS environments without sharing root credentials, personal IAM credentials, or other long-lived account credentials.

AWS IAM roles provide a mechanism for granting an external party access to specific AWS resources without creating a permanent IAM user for that party.

This repository provides example IAM role configurations for different types of consulting engagements, including:

- Infrastructure audits.
- Infrastructure and operating system audits.
- Infrastructure, operating system, and application code audits.
- AWS infrastructure migrations.
- CI/CD pipeline configuration.
- Lambda development.
- Infrastructure upgrades.

Each engagement template is intended to define a specific set of permissions appropriate to the work being performed.

The templates are provided in two formats:

- **AWS CloudFormation:** Declarative AWS infrastructure templates.
- **Terraform:** Infrastructure as Code configurations for provisioning AWS resources.

Clients can review either implementation and choose their preferred deployment method.

## How Access Works

The access model uses an IAM role in the client's AWS account that Aldera can assume through AWS Security Token Service (STS).

The client creates the role in their own AWS account. The role contains:

1. A trust policy specifying which AWS principal is permitted to assume the role.
2. A permissions policy specifying which AWS actions the role is allowed to perform.
3. An external ID condition to help mitigate the confused deputy problem when using third-party role assumption.

Once the role has been created and the client has authorized the engagement, Aldera can request temporary security credentials through AWS STS.

These credentials are used to access the client's AWS environment within the permissions granted to the role.

<em>Conceptual access flow:</em>

```text
+-----------------------------+
|       Client AWS Account    |
|                             |
|  Client reviews template    |
|             |               |
|             v               |
|  Creates dedicated IAM role |
|             |               |
|             v               |
|  Trust policy + permissions |
|             |               |
+-------------|---------------+
              |
              | Role assumption
              | using AWS STS
              v
+-----------------------------+
|   Aldera Cloud Architecture |
|                             |
|  Assumes authorized role    |
|             |               |
|             v               |
|  Receives temporary AWS     |
|  security credentials       |
|             |               |
|             v               |
|  Performs agreed work       |
|  within granted permissions|
+-----------------------------+
```

The client does not need to share their AWS root credentials or create a permanent IAM user for Aldera.

### Important: Temporary Credentials vs. IAM Role Lifetime

AWS STS credentials issued when assuming a role are temporary and expire after their configured session duration.

However, the IAM role itself remains in the client's AWS account until it is modified or deleted.

Deleting the IAM role revokes the ability to assume it again. Existing temporary sessions may remain valid until they expire, so clients should not assume that deleting the role immediately invalidates every credential already issued.

For more information, see [Revoking Access](docs/revoking-access.md).

## Repository Structure

The repository is organized by engagement type.

```text
aws-consulting-access-roles/
├── README.md
├── LICENSE
├── SECURITY.md
├── .gitignore
├── .github/
│   └── workflows/
│       └── validate.yml
├── docs/
│   ├── how-access-works.md
│   ├── revoking-access.md
│   └── permissions-matrix.md
├── audits/
│   ├── infra-audit/
│   │   ├── README.md
│   │   ├── cloudformation/
│   │   │   └── template.yml
│   │   └── terraform/
│   │       └── main.tf
│   ├── infra-and-os-audit/
│   └── infra-os-and-code-audit/
├── migrations/
├── cicd/
├── lambda-development/
├── infrastructure-upgrades/
└── scripts/
```

### Directory Descriptions

| Directory | Purpose |
|---|---|
| `audits/` | IAM roles for infrastructure, operating system, and application audits. |
| `migrations/` | Access configurations for AWS migration engagements. |
| `cicd/` | Access configurations for CI/CD implementation and deployment automation. |
| `lambda-development/` | Access configurations for authorized Lambda development and deployment work. |
| `infrastructure-upgrades/` | Access configurations for infrastructure modifications and upgrades. |
| `docs/` | Documentation covering access, permissions, and revocation. |
| `scripts/` | Supporting scripts for validation and other documented operations. |
| `.github/workflows/` | Automated validation workflows. |

Each engagement directory may contain a README explaining its intended scope, a CloudFormation template, and a Terraform configuration.

## Available Engagement Templates

The repository is organized around the type of work being performed rather than providing one universal role with broad administrative permissions.

### Infrastructure Audit

Provides the permissions necessary to inspect relevant AWS infrastructure configuration and resources.

Depending on the scope, this may include read-only access to:

- EC2 instances and configurations.
- VPCs, subnets, route tables, and security groups.
- Elastic Load Balancers.
- RDS database configurations.
- S3 bucket configurations.
- IAM configuration and policies.
- CloudWatch metrics, alarms, and logs.
- CloudTrail configuration and event information.
- Relevant networking and security settings.

The infrastructure audit role is intended for assessment and review rather than infrastructure modification.

See [`audits/infra-audit/`](audits/infra-audit/).

### Infrastructure and Operating System Audit

Extends an infrastructure assessment to include authorized inspection of operating system configuration on relevant instances.

Depending on the engagement, additional access may be required through an approved mechanism such as AWS Systems Manager Session Manager.

Access to the operating system is separate from ordinary AWS resource inspection and should be explicitly authorized by the client.

See [`audits/infra-and-os-audit/`](audits/infra-and-os-audit/).

### Infrastructure, Operating System, and Code Audit

Provides access required for an assessment that includes infrastructure, operating system configuration, and application code.

This may involve additional permissions or access mechanisms for:

- Systems Manager sessions.
- Application deployment directories.
- Relevant configuration files.
- Source code repositories.
- Build and deployment configuration.

Access to source code repositories and other external services may require separate authorization. An AWS IAM role does not automatically grant access to GitHub, third-party hosting providers, or other external systems.

See [`audits/infra-os-and-code-audit/`](audits/infra-os-and-code-audit/).

### Migrations

Contains access configurations for authorized AWS migration engagements.

Depending on the migration scope, these roles may require permissions to provision infrastructure, configure networking, migrate databases, transfer files, and deploy applications.

Migration permissions should be tailored to the agreed implementation plan and target architecture.

### CI/CD

Contains access configurations for implementing or modifying continuous integration and continuous deployment pipelines.

These engagements may involve permissions for services such as:

- AWS CodeBuild.
- AWS CodePipeline.
- AWS CodeDeploy.
- Amazon ECR.
- AWS IAM roles and policies required by deployment services.
- Relevant application hosting resources.

CI/CD roles require particular care because deployment permissions can allow changes to production applications and infrastructure.

### Lambda Development

Contains access configurations for authorized AWS Lambda development and deployment work.

Depending on the scope, this may include permissions for:

- Creating and updating Lambda functions.
- Configuring function settings.
- Managing deployment packages.
- Configuring event sources and triggers.
- Managing relevant execution roles.
- Reviewing CloudWatch logs.

The permissions required to deploy a Lambda function are not necessarily the same as the permissions required by the function when it executes. Function execution roles should be designed separately around the function's runtime responsibilities.

### Infrastructure Upgrades

Contains access configurations for authorized infrastructure modifications.

Examples include:

- Modifying EC2 configurations.
- Updating networking resources.
- Configuring load balancers.
- Modifying database infrastructure.
- Updating storage configuration.
- Implementing infrastructure automation.

These roles may include write permissions and should only be deployed after the client has reviewed and approved the proposed changes.

## Choosing a Deployment Method

Each engagement template may provide both CloudFormation and Terraform implementations.

### AWS CloudFormation

CloudFormation allows clients to deploy the IAM role directly through AWS without needing to configure a separate Terraform environment.

The client can review the template, inspect the proposed changes, and deploy the resulting stack.

### Terraform

Terraform provides an alternative for clients who prefer managing IAM roles and related AWS resources through Terraform.

The Terraform configuration can be reviewed and incorporated into an existing infrastructure repository or deployed independently, depending on the client's environment.

### Which Should You Use?

Both implementations are intended to create equivalent access configurations for the same engagement scope.

Clients should select the implementation that best fits their existing infrastructure management practices.

**Important:** Do not deploy both implementations for the same engagement unless there is a specific reason to do so. Doing so may create duplicate IAM roles and increase the complexity of access management.

## Security Principles

The templates in this repository are designed around several security principles.

### 1. Client Ownership and Control

The IAM role is created within the client's AWS account.

The client controls:

- Whether the role is created.
- Which template is deployed.
- Which permissions are granted.
- Which AWS resources are accessible.
- Whether the role remains active.
- When the role is removed.

### 2. Least Privilege

Roles should grant only the permissions necessary to perform the agreed consulting work.

Read-only engagements should not receive unnecessary write permissions. Deployment and migration engagements should receive only the additional permissions required for their specific scope.

Where practical, policies should restrict access to specific resources rather than granting permissions across an entire AWS account.

### 3. External ID

The trust policies use an external ID condition as an additional safeguard when a third party assumes a role in a client's AWS account.

An external ID helps mitigate the confused deputy problem.

It is not a password, authentication factor, or substitute for a properly configured trust policy.

### 4. Temporary Security Credentials

AWS STS issues temporary credentials when the authorized role is assumed.

These credentials expire after the configured session duration.

### 5. Separation of Engagements

Different consulting engagements have different permission requirements.

Separate roles help prevent a role created for a read-only audit from automatically granting permissions needed for a later infrastructure migration or deployment.

### 6. Transparency

Clients can inspect the CloudFormation templates, Terraform configurations, trust policies, and permission policies before deploying them.

The permissions associated with each engagement are documented so that clients can understand what access is being granted.

## Before Deploying a Template

Before deploying any template, clients should:

1. Identify the engagement type and select the corresponding directory.
2. Read the engagement-specific README.
3. Review the CloudFormation template or Terraform configuration.
4. Review the trust policy and verify the trusted AWS principal.
5. Review the external ID condition and confirm that the expected value is used.
6. Review all permissions and resource restrictions.
7. Confirm that the permissions match the agreed consulting scope.
8. Review the proposed changes before applying them.
9. Deploy the role using an appropriately authorized administrator or deployment identity.
10. Verify that the role has been created as expected.

Do not deploy a template without reviewing its contents.

Templates should be customized when necessary to account for the client's AWS environment, resource naming conventions, organizational security policies, and engagement requirements.

### Template Placeholders

Some templates may contain placeholders for values that must be supplied by the client or consultant.

Examples include:

- Trusted AWS account ID.
- External ID.
- IAM role name.
- AWS region.
- Resource ARNs.
- Optional resource restrictions.

All placeholders must be replaced with the correct values before deployment.

Never commit actual credentials, secret access keys, private keys, passwords, or other sensitive information to this repository.

## Revoking Access

Clients retain the ability to revoke Aldera's access to their AWS account.

When an engagement is complete, the client should remove the dedicated IAM role or otherwise revoke the relevant trust relationship and permissions.

The exact cleanup procedure depends on how the role was deployed.

For CloudFormation deployments, the client can delete the corresponding CloudFormation stack, provided it contains only resources intended to be removed.

For Terraform deployments, the client can use the appropriate Terraform configuration to destroy the resources created for the engagement, after reviewing the planned changes.

Clients should also consider:

- Checking for additional IAM policies or resources created during the engagement.
- Reviewing any temporary access mechanisms.
- Confirming that no unnecessary credentials or permissions remain.
- Reviewing CloudTrail events where appropriate.
- Removing any additional external service access granted for the engagement.

See [`docs/revoking-access.md`](docs/revoking-access.md) for further instructions.

## Permissions and Scope

The permissions granted by each template are specific to its intended engagement type.

The repository includes a permissions matrix to help clients understand the services and actions associated with each access configuration.

See [`docs/permissions-matrix.md`](docs/permissions-matrix.md).

A few important considerations:

- AWS permissions are not automatically limited to a particular region unless the policy explicitly enforces regional restrictions.
- Some AWS actions do not support resource-level restrictions and may require `"Resource": "*"`.
- Some read-only AWS operations may expose sensitive configuration or metadata.
- Certain operations require access to related resources or supporting services.
- IAM permissions alone do not guarantee that an operation will succeed; organizational policies, service control policies, permission boundaries, resource policies, and other controls may also apply.
- Permissions required for an engagement may change if its scope changes.

Clients should review the actual policies rather than relying solely on the engagement name or directory description.

## Validation and Testing

This repository may include automated checks to validate the structure and syntax of the CloudFormation and Terraform configurations.

The GitHub Actions workflow is located at:

`.github/workflows/validate.yml`

Validation can help identify malformed templates, configuration errors, and certain policy issues.

However, automated validation does not guarantee that a template is secure, that every permission is necessary, or that the resulting role is appropriate for a particular AWS environment.

Templates should be reviewed and tested before being deployed into production accounts.

## Security Issues

If you discover a potential security vulnerability, overly permissive policy, or other security concern involving this repository, please follow the reporting instructions in [`SECURITY.md`](SECURITY.md).

Please do not publish sensitive client information, credentials, account identifiers, or exploitable details in a public issue.

## Disclaimer

These templates are provided as examples to support authorized consulting engagements.

They are not a substitute for reviewing your organization's security requirements, AWS account configuration, or internal access-management policies.

The permissions required for an engagement depend on its scope and the client's environment. Templates may need to be modified before deployment.

The client is responsible for reviewing and approving the permissions granted within its AWS account.

Aldera Cloud Architecture Inc. will only access client environments for which it has been explicitly authorized and only for the agreed scope of work.

No template or access configuration can guarantee absolute security. Clients should independently review and validate the configurations before deployment.

## License

See [`LICENSE`](LICENSE.md) for licensing information.

---

**Aldera Cloud Architecture Inc.**

AWS infrastructure architecture, deployment, modernization, and consulting.

[https://aldera.io](https://aldera.io)
