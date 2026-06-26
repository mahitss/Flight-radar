# Deployment Guide: Local & Kubernetes Production

This guide describes containerization, local execution, and production deployments.

## 1. Local execution
To run SkylineIQ locally without EKS:
1. Spin up backing stores:
   ```bash
   make db-up
   ```
2. Launch Python microservices:
   ```bash
   make run-backend
   make run-gateway
   make run-ai
   make run-notifications
   ```
3. Start the Next.js frontend:
   ```bash
   make run-frontend
   ```

## 2. Production Kubernetes & Helm
1. Apply infrastructure templates using Terraform:
   ```bash
   cd infrastructure/terraform
   terraform init && terraform apply
   ```
2. Build and push ECR Docker images using the Make target:
   ```bash
   make build
   ```
3. Deploy the application stack using Helm:
   ```bash
   cd infrastructure/helm
   helm install skylineiq-release ./ -f values.yaml
   ```
   This deploys backend pods, WebSocket gateways, notification workers, and AI services.
