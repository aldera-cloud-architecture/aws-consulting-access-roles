# Revoking Aldera's AWS Access

This document explains how to revoke the AWS access granted to Aldera Cloud Architecture Inc. through the IAM roles created using the templates in this repository.

**You retain control of your AWS account and can revoke Aldera's access at any time.** You do not need Aldera's permission to remove access.

## 1. Identify the Access Resources

Before revoking access, identify the IAM role and any related resources created for the engagement.

Depending on how the template was deployed, these resources may include:

- An IAM role that Aldera assumes to access your AWS account.
- IAM policies attached to that role.
- Managed IAM policies created specifically for the engagement.
- Supporting resources created by the CloudFormation stack or Terraform configuration.

Refer to the deployment documentation and the outputs of your deployment to identify the relevant resources.

Be careful not to delete unrelated IAM roles, policies, or infrastructure belonging to your organization.

## 2. Revoke Access Through CloudFormation

If you deployed the access template using AWS CloudFormation, you can remove the resources by deleting the corresponding CloudFormation stack.

1. Sign in to the AWS Management Console.
2. Navigate to **CloudFormation**.
3. Select the stack created when deploying the Aldera access template.
4. Review the stack resources to confirm that you have selected the correct stack.
5. Choose **Delete** and confirm the operation.
6. Wait for the stack deletion to complete.

Alternatively, you can delete the stack using the AWS CLI:

```bash
aws cloudformation delete-stack \
  --stack-name YOUR_STACK_NAME \
  --region YOUR_AWS_REGION
```

You can check the deletion status with:

```bash
aws cloudformation describe-stacks \
  --stack-name YOUR_STACK_NAME \
  --region YOUR_AWS_REGION
```

Once deletion has completed, the IAM resources managed by the stack should be removed, subject to any deletion failures or resources that were retained.

## 3. Revoke Access Through Terraform

If you deployed the access template using Terraform, navigate to the directory containing the configuration and the state associated with the deployment.

Run:

```bash
terraform init
terraform plan -destroy
```

Review the proposed changes carefully. Confirm that Terraform intends to remove only the resources associated with the Aldera access configuration.

If the plan is correct, execute:

```bash
terraform destroy
```

Terraform will prompt you to confirm the operation.

**Important:** Make sure you are using the correct Terraform workspace, backend, and state file. Do not delete a shared state file or destroy unrelated infrastructure.

If the Terraform state is unavailable, do not attempt to recreate or destroy resources blindly. You can instead revoke the IAM role directly through the AWS Management Console or AWS CLI.

## 4. Manually Revoke Access Through AWS IAM

If you prefer to revoke access manually, or if you need to revoke access without waiting for a CloudFormation or Terraform deployment to be removed, you can modify or delete the IAM role directly.

### Option A: Remove Aldera's Ability to Assume the Role

You can remove Aldera's principal from the role's trust policy or modify the trust policy so that Aldera is no longer authorized to assume the role.

To do this through the AWS Management Console:

1. Navigate to **IAM**.
2. Select **Roles**.
3. Locate the IAM role created for the engagement.
4. Open the role's **Trust relationships** tab.
5. Edit the trust policy and remove the authorization granted to Aldera.
6. Save the updated policy.

This prevents new role assumptions that no longer satisfy the trust policy.

### Option B: Remove the Role's Permissions

You can also remove the permissions associated with the IAM role.

For example, you can detach the policies attached to the role or modify them so that the role no longer has the permissions previously granted.

An explicit deny can also be applied through an appropriate policy or other AWS authorization control, where applicable.

Removing permissions can prevent further authorized API operations, although the exact effect depends on the applicable AWS authorization policies and resource-level access controls.

### Option C: Delete the IAM Role

You can delete the IAM role entirely.

Before deleting it, detach any attached managed policies and remove any inline policies if required.

Deleting the role prevents future assumptions of that role. However, it does not necessarily invalidate temporary credentials that were already issued through STS. See the section below.

## 5. Important: Existing Temporary Credentials

Aldera accesses your AWS account by assuming an IAM role through AWS Security Token Service (STS).

STS issues temporary security credentials that include:

- An access key ID.
- A secret access key.
- A session token.
- An expiration time.

These credentials are temporary and expire automatically.

**Deleting the IAM role or modifying its trust policy does not necessarily invalidate temporary credentials that have already been issued.**

As a result, an existing session may remain usable until its credentials expire, subject to applicable AWS authorization checks and other restrictions.

For this reason, if you need to revoke access urgently, do not rely exclusively on deleting the role.

Consider the following additional measures:

1. Modify the role's permissions or apply an appropriate explicit deny to prevent further access.
2. Review the applicable IAM policies, permission boundaries, service control policies, and resource policies.
3. Identify the active sessions associated with the role.
4. If necessary, use AWS-supported session revocation controls, such as an IAM role policy that denies requests from sessions issued before a specified time.
5. Review CloudTrail activity to identify API calls made by the role.

The appropriate approach depends on the urgency of the revocation and the resources involved.

For emergency revocation, consult AWS documentation or your organization's AWS administrator to ensure that the controls applied cover the relevant access paths.

## 6. Verify That Access Has Been Revoked

After removing the access resources or modifying the role, verify that Aldera can no longer obtain or use the intended access.

Recommended checks include:

- Confirm that the IAM role has been deleted or that its trust policy no longer permits Aldera to assume it.
- Confirm that the relevant IAM policies have been removed or modified.
- Review CloudTrail for recent `AssumeRole` events associated with the engagement.
- Review subsequent API activity associated with the role's sessions.
- Check for additional access mechanisms that may have been created separately during the engagement.

Remember that IAM access is separate from access to other services and systems.

For example, removing an AWS IAM role does not automatically revoke:

- GitHub repository access.
- Access to third-party SaaS platforms.
- Operating system accounts or SSH keys.
- Other IAM users or roles created independently of the access template.
- Credentials or permissions granted through separate integrations.

If any of these were provided as part of the engagement, revoke them separately.

## 7. Contact Aldera

If you would like assistance identifying the resources created for an engagement or verifying that access has been removed, contact:

**Aldera Cloud Architecture Inc.**  
Email: [security@aldera.io](mailto:security@aldera.io)

You can revoke access independently at any time. You do not need to wait for a response from Aldera.

## 8. Additional Resources

- [AWS IAM Roles](https://docs.aws.amazon.com/IAM/latest/UserGuide/id_roles.html)
- [AWS Security Token Service](https://docs.aws.amazon.com/STS/latest/APIReference/welcome.html)
- [AWS CloudFormation Stack Deletion](https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/cfn-console-delete-stack.html)
- [Terraform Destroy](https://developer.hashicorp.com/terraform/cli/commands/destroy)
- [AWS CloudTrail](https://docs.aws.amazon.com/awscloudtrail/latest/userguide/cloudtrail-user-guide.html)

---

**Disclaimer:** This document provides general instructions for revoking the AWS access established through this repository. The exact steps may vary depending on your AWS configuration, deployment method, and any additional access mechanisms established during an engagement. You remain responsible for reviewing your AWS account and ensuring that all access granted to third parties is appropriately managed.
