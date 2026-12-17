# Deploying Shaadi Seating Solver

Everything here is free-tier friendly. New AWS accounts also get up to $200 in
credits through the hackathon.

## 0. One-time setup

1. Verify your student status on **AWS Builder Center** (SheerID). It is mandatory
   for the hackathon and takes about two minutes.
2. Install the AWS CLI and SAM CLI:

   ```sh
   brew install awscli aws-sam-cli
   ```

3. Configure credentials: `aws configure` (region `ap-south-1` works well from India).

## 1. Deploy the backend

```sh
cd infra
sam build
sam deploy --guided
```

`samconfig.toml` already holds sensible answers (stack `shaadi-seating-solver`,
region `ap-south-1`, IAM capability). Accept them, or run `sam deploy` directly
after the first guided deploy.

Note the outputs:

- `ApiUrl` - the HTTP API endpoint
- `StateMachineArn` - the Step Functions solver

Smoke test:

```sh
curl -X POST "$API_URL/solve"      # returns the full seating payload
curl "$API_URL/event"              # same event, persisted in DynamoDB
```

## 2. Host the frontend on Amplify

1. Push the repo to GitHub.
2. Amplify Console -> **Host a web app** -> connect the repo.
3. Amplify detects `amplify.yml`; the artifact is `frontend/` (static files, no build).
4. Add the API rewrite so `/api/*` reaches API Gateway:
   **Rewrites and redirects** -> source `/api/<*>`, target
   `<ApiUrl>/<*>`, type **200 (rewrite)**.
5. Deploy. The app is live at the Amplify URL.

If you prefer S3 + CloudFront instead of Amplify, put `frontend/` in a bucket and
add a CloudFront behavior for `/api/*` pointing at the API Gateway origin.

## 3. Clean up

When the hackathon is over:

```sh
cd infra
sam delete
```

And delete the Amplify app from the console.
