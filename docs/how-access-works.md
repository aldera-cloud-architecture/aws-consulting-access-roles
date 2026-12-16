# How AWS Access Works

This document explains how Aldera Cloud Architecture Inc. obtains authorized access to client-owned AWS environments when performing consulting engagements.

The access model is designed to give clients control over their AWS accounts while allowing Aldera to perform the specific work agreed upon during an engagement.

Rather than requesting AWS root credentials, personal IAM credentials, or permanent IAM user access, Aldera uses dedicated AWS IAM roles that clients create and control within their own AWS accounts.

These roles allow Aldera to request temporary security credentials through AWS Security Token Service (STS).

This document describes the access architecture, the role assumption process, and the responsibilities of both parties.

## 1. Overview

AWS IAM roles provide a mechanism for granting permissions to an external AWS principal without creating a permanent IAM user for that principal.

For a consulting engagement, the process generally works as follows:

1. Aldera identifies the AWS permissions required for the agreed scope of work.
2. Aldera provides the client with a CloudFormation template or Terraform configuration.
3. The client reviews the template, including its trust policy and permissions policy.
4. The client deploys the template within their AWS account.
5. Aldera requests authorization to assume the newly created IAM role through AWS STS.
6. AWS evaluates the role's trust policy and, if authorized, issues temporary security credentials.
7. Aldera uses those credentials to perform the agreed consulting work within the permissions granted by the role.
8. When the engagement is complete, the client can remove or modify the role to revoke future access.

The client retains ownership and administrative control of their AWS account throughout the engagement.

## 2. Access Architecture

The access model involves two AWS accounts:

- **Client AWS account:** The account containing the infrastructure and resources being assessed, modified, or deployed.
- **Aldera AWS account:** The account containing the AWS principal that Aldera uses to request access to the client's environment.

The client creates an IAM role in their own AWS account. That role establishes a trust relationship with an authorized AWS principal controlled by Aldera.

The role also contains the permissions necessary for the agreed consulting work.

Conceptually, the architecture looks like this:

```text
+--------------------------------------+
|          CLIENT AWS ACCOUNT          |
|                                      |
|  +--------------------------------+  |
|  |       Dedicated IAM Role       |  |
|  |                                |  |
|  |  Trust Policy                  |  |
|  |  - Trusted Aldera Principal    |  |
|  |  - External ID Condition       |  |
|  |                                |  |
|  |  Permissions Policy            |  |
|  |  - Authorized AWS Actions      |  |
|  |  - Resource Restrictions       |  |
|  +--------------------------------+  |
|                 ^                    |
+-----------------|--------------------+
                  |
                  | AssumeRole request
                  | through AWS STS
                  |
+-----------------|--------------------+
|                 |                    |
|          ALDERA AWS ACCOUNT          |
|                 |                    |
|  +--------------+-----------------+  |
|  |       Authorized Principal     |  |
|  |                                |  |
|  |  Requests permission to assume |  |
|  |  the client's IAM role         |  |
|  +--------------------------------+  |
|                                      |
+--------------------------------------+
                  |
                  v
          Temporary credentials
                  |
                  v
       Authorized AWS API operations
```

The IAM role is created and maintained in the client's AWS account. Aldera does not need to create an IAM user inside the client's account.

## 3. Understanding the IAM Role

The IAM role created for an engagement contains two important policy components:

1. A trust policy.
2. A permissions policy.

These policies serve different purposes.

### 3.1 Trust Policy

The trust policy determines which AWS principals are allowed to assume the role.

For an external consulting engagement, the trust policy should identify the specific AWS principal authorized to access the client's account.

It can also include additional conditions, such as an external ID requirement.

Conceptually, the trust relationship answers:

**Who is allowed to assume this role?**

For example, the trust policy may authorize a specific IAM role in Aldera's AWS account to assume the client's dedicated consulting role.

The client should verify that the trusted AWS account and principal match the information supplied by Aldera.

The trust policy should not grant access to an entire AWS account unnecessarily when a more specific principal can be identified.

### 3.2 Permissions Policy

The permissions policy determines what the assumed role is allowed to do after successful role assumption.

Conceptually, the permissions policy answers:

**What is the authorized principal allowed to do after assuming this role?**

The permissions depend on the consulting engagement.

For example:

- An infrastructure audit may require read-only access to EC2, VPC, RDS, S3, IAM, and CloudWatch configuration.
- An operating system audit may additionally require appropriately scoped Systems Manager access.
- A migration engagement may require permissions to provision and configure selected AWS resources.
- A CI/CD engagement may require permissions to configure deployment pipelines and related infrastructure.

The permissions should be limited to the resources and operations required for the agreed scope of work.

A role intended for an infrastructure audit should not automatically receive permissions to modify or delete infrastructure.

### 3.3 Additional AWS Restrictions

The effective permissions of an assumed role may be restricted by other AWS authorization mechanisms.

These can include:

- AWS Organizations service control policies (SCPs).
- IAM permissions boundaries.
- Resource-based policies.
- Session policies.
- Explicit deny statements.
- Other applicable AWS authorization controls.

An IAM role granting a permission does not guarantee that the operation will be permitted. All applicable authorization controls must allow the requested action.

## 4. Understanding the External ID

The external ID is an additional condition used when a third party assumes a role in another AWS account.

It helps protect against a security issue known as the *confused deputy problem*.

In a cross-account consulting arrangement, a client may authorize an external party to assume an IAM role in their account.

The external ID condition provides an additional way to distinguish the intended role-assumption request from an unintended or improperly associated request.

The trust policy can require AWS STS requests to include the expected external ID.

### Important Security Considerations

An external ID:

- Is not an AWS password.
- Is not an authentication factor.
- Does not replace the trust policy.
- Does not independently authorize access to an AWS account.
- Does not replace careful selection of the trusted AWS principal.

The trusted principal and external ID condition should be configured together.

Clients should use the external ID provided for their specific engagement and verify that it matches the value configured in the trust policy.

For additional information, see the AWS documentation on [cross-account role access](https://docs.aws.amazon.com/IAM/latest/UserGuide/id_roles_common-scenarios_third-party.html).

## 5. Role Assumption Through AWS STS

Once the client has created the IAM role, Aldera can request access through AWS Security Token Service.

The AWS STS `AssumeRole` API operation allows an authorized principal to request temporary security credentials for an IAM role.

The request includes information such as:

- The Amazon Resource Name (ARN) of the IAM role.
- The external ID, where required by the trust policy.
- A session name identifying the role-assumption session.
- An optional session duration, subject to AWS configuration and service limits.

AWS evaluates the request against the role's trust policy and applicable authorization controls.

If the request is authorized, AWS STS returns temporary security credentials.

These credentials consist of:

- An access key ID.
- A secret access key.
- A session token.
- An expiration time.

The credentials are temporary and are valid only for the issued session.

### Example Role-Assumption Command

The following is an illustrative AWS CLI example:

```bash
aws sts assume-role \
    --role-arn arn:aws:iam::123456789012:role/AlderaConsultingAccess \
    --role-session-name aldera-engagement \
    --external-id YOUR_EXTERNAL_ID
```

The account ID, role name, and external ID above are placeholders. Actual values must be supplied for the authorized engagement.

The command returns temporary credentials in its response.

These credentials should be handled securely and must never be committed to source code repositories, included in logs, or shared through unsecured communication channels.

### Session Duration

IAM role sessions have a maximum duration configured by the role's administrator, subject to AWS STS limits.

The duration should be appropriate for the engagement and should not be longer than necessary.

Temporary credentials expire automatically at the end of the session.

Aldera may need to request a new session when additional work is required.

## 6. Using Temporary Credentials

After successfully assuming the role, Aldera can use the temporary credentials to interact with authorized AWS services.

For example, the credentials can be used with:

- AWS CLI.
- AWS SDKs.
- Terraform.
- Other AWS-compatible tools and applications.

The tools operate using the permissions associated with the assumed role rather than the permissions of the original Aldera AWS principal.

This means that an AWS API operation is subject to the permissions granted by the client's IAM role and any additional applicable AWS authorization controls.

### Example AWS CLI Configuration

Temporary credentials can be supplied through an AWS CLI profile or another approved credential-provider mechanism.

An illustrative profile configuration looks like this:

```ini
[profile client-engagement]
region = us-east-1
```

The preferred approach is to configure the AWS CLI to assume the client role using an authorized source profile and the appropriate role-assumption settings, rather than manually storing temporary secret keys in configuration files.

For example:

```ini
[profile client-engagement]
role_arn = arn:aws:iam::123456789012:role/AlderaConsultingAccess
source_profile = aldera
external_id = YOUR_EXTERNAL_ID
role_session_name = aldera-engagement
region = us-east-1
```

Here, `aldera` represents an already configured source profile that has permission to request the role assumption.

The actual profile configuration will depend on Aldera's credential-management setup and the client's role configuration.

Temporary credentials should never be embedded directly in application source code or committed to Git repositories.

## 7. Monitoring and Auditability

AWS provides several services that can help clients monitor and investigate activity within their accounts.

### AWS CloudTrail

AWS CloudTrail records AWS account activity, including relevant API events associated with IAM role assumption and subsequent resource operations.

Clients can use CloudTrail to investigate actions performed by assumed roles, subject to the applicable event recording, retention, and configuration settings.

Role sessions can also use identifiable session names to help distinguish consulting activity from other account activity.

### Amazon CloudWatch

Amazon CloudWatch can provide operational visibility through metrics, logs, and alarms.

Depending on the engagement and the client's configuration, CloudWatch may help monitor application behavior, infrastructure performance, and relevant operational events.

### Client Responsibilities

Clients should retain appropriate logging and monitoring configurations in their AWS accounts.

Aldera does not assume that CloudTrail, CloudWatch, or other logging services are enabled or configured correctly merely because an IAM role has been deployed.

If logging or monitoring configuration is part of the engagement, its scope should be explicitly agreed upon.

## 8. Revoking Access

The client can revoke Aldera's ability to assume the dedicated IAM role at any time.

The most straightforward method is to delete the IAM role created for the engagement.

Alternatively, the client can modify the trust policy to remove the authorized Aldera principal or otherwise prevent further role assumption.

Deleting or modifying the role prevents future role-assumption requests from succeeding, subject to the resulting AWS authorization configuration.

### Important: Existing Sessions

Deleting the role or changing its trust policy does not necessarily invalidate temporary credentials that were already issued.

Existing STS credentials may remain usable until they expire, subject to AWS authorization behavior and any additional controls applied.

If immediate containment is necessary, the client should take appropriate additional steps rather than relying solely on role deletion.

These may include applying explicit denies or other suitable authorization restrictions and reviewing relevant activity through CloudTrail.

See [`revoking-access.md`](revoking-access.md) for detailed cleanup instructions.

## 9. Separation of Engagements

Different consulting engagements require different permissions.

For this reason, the repository contains separate access configurations for different types of work.

For example:

| Engagement | Intended access |
|---|---|
| Infrastructure audit | Read-only infrastructure inspection |
| Infrastructure and OS audit | Infrastructure inspection and separately authorized OS access |
| Infrastructure, OS, and code audit | Infrastructure, OS, and separately authorized code access |
| Migration | Scoped infrastructure creation and modification |
| CI/CD configuration | Scoped pipeline and deployment permissions |
| Lambda development | Scoped Lambda development and deployment permissions |
| Infrastructure upgrades | Scoped infrastructure modifications |

A role created for one engagement should not automatically be reused for unrelated work without reviewing its permissions and obtaining the appropriate authorization.

If the scope of an engagement changes, the access requirements should be reviewed and approved before additional permissions are granted.

## 10. Client Responsibilities

The client remains responsible for controlling access to its AWS account.

Before deploying a role, the client should:

- Review the relevant CloudFormation or Terraform configuration.
- Verify the trusted AWS principal.
- Verify the external ID condition.
- Review the permissions policy.
- Confirm that the requested permissions match the agreed engagement scope.
- Confirm that organizational security policies permit the proposed access.
- Deploy the template using an appropriately authorized identity.

During the engagement, the client should retain appropriate account monitoring and logging.

When the engagement is complete, the client should remove or modify the role and review any additional access granted for the work.

## 11. Aldera's Responsibilities

Aldera will:

- Request only the AWS access necessary for the agreed engagement.
- Provide the relevant access template for client review.
- Explain the intended permissions and access requirements.
- Use the assumed role only for authorized consulting work.
- Handle temporary credentials securely.
- Avoid storing credentials in source code or public repositories.
- Avoid sharing client credentials or sensitive account information through unsecured channels.
- Notify the client when additional permissions are required.
- Cooperate with access revocation and engagement cleanup.

Any change to the agreed scope that requires additional permissions should be discussed and authorized before those permissions are used.

## 12. Additional Documentation

For more information, consult the following repository documents:

- [`README.md`](../README.md) — Repository overview and available engagement templates.
- [`permissions-matrix.md`](permissions-matrix.md) — Overview of the permissions associated with each engagement.
- [`revoking-access.md`](revoking-access.md) — Instructions for removing or restricting access.

For additional AWS documentation:

- [AWS IAM Roles](https://docs.aws.amazon.com/IAM/latest/UserGuide/id_roles.html)
- [Cross-account role access](https://docs.aws.amazon.com/IAM/latest/UserGuide/id_roles_common-scenarios_third-party.html)
- [AWS STS AssumeRole API](https://docs.aws.amazon.com/STS/latest/APIReference/API_AssumeRole.html)
- [Temporary security credentials](https://docs.aws.amazon.com/IAM/latest/UserGuide/id_credentials_temp.html)
- [AWS CloudTrail](https://docs.aws.amazon.com/awscloudtrail/latest/userguide/cloudtrail-user-guide.html)

---

**Aldera Cloud Architecture Inc.**

AWS infrastructure architecture, deployment, modernization, and consulting.

[https://aldera.io](https://aldera.io)
