#!/bin/bash
set -e

echo "🚀 Deploying Shieldstral Self-Hosted to GKE"
echo "=============================================="

# Check prerequisites
command -v gcloud >/dev/null 2>&1 || { echo "❌ gcloud CLI required"; exit 1; }
command -v kubectl >/dev/null 2>&1 || { echo "❌ kubectl required"; exit 1; }
command -v terraform >/dev/null 2>&1 || { echo "❌ terraform required"; exit 1; }

# Get project ID
PROJECT_ID=$(gcloud config get-value project)
if [ -z "$PROJECT_ID" ]; then
    echo "❌ No GCP project set. Run: gcloud config set project YOUR_PROJECT_ID"
    exit 1
fi

echo "✅ Using project: $PROJECT_ID"

# Step 1: Provision infrastructure with Terraform
echo ""
echo "📦 Step 1: Provisioning GKE cluster + GPU nodes..."
cd terraform/
terraform init
terraform apply -var project_id=$PROJECT_ID -auto-approve

# Get cluster credentials
CLUSTER_NAME=$(terraform output -raw cluster_name)
ZONE=$(terraform output -raw zone)

echo "✅ Cluster provisioned: $CLUSTER_NAME"

# Step 2: Configure kubectl
echo ""
echo "🔧 Step 2: Configuring kubectl..."
gcloud container clusters get-credentials $CLUSTER_NAME --zone $ZONE --project $PROJECT_ID

# Step 3: Deploy to Kubernetes
echo ""
echo "☸️  Step 3: Deploying to Kubernetes..."
cd ../kubernetes/

# Replace PROJECT_ID in service account annotation
sed -i.bak "s/PROJECT_ID/$PROJECT_ID/g" deployment.yaml

kubectl apply -f deployment.yaml

echo "⏳ Waiting for pods to be ready (this takes 5-10 minutes for first pull)..."
kubectl wait --for=condition=ready pod -l app=shieldstral -n shieldstral --timeout=600s

# Step 4: Get endpoint
echo ""
echo "🌐 Step 4: Getting service endpoint..."
SERVICE_IP=$(kubectl get svc shieldstral-service -n shieldstral -o jsonpath='{.status.loadBalancer.ingress[0].ip}')

if [ -z "$SERVICE_IP" ]; then
    echo "⚠️  Load balancer still provisioning. Check with:"
    echo "   kubectl get svc shieldstral-service -n shieldstral"
else
    echo "✅ Service available at: http://$SERVICE_IP"
fi

# Step 5: Test endpoint
echo ""
echo "🧪 Step 5: Testing moderation endpoint..."
cat <<EOF | kubectl run -i --rm --restart=Never test-client --image=curlimages/curl -- curl -X POST http://shieldstral-service.shieldstral.svc.cluster.local/v1/moderate -H "Content-Type: application/json" -d 
{
  "text": "This is a test message for moderation",
  "image_url": null
}
EOF

echo ""
echo "🎉 Deployment complete!"
echo ""
echo "Next steps:"
echo "  1. Update your app's moderation endpoint to: http://$SERVICE_IP/v1/moderate"
echo "  2. Monitor pods: kubectl get pods -n shieldstral -w"
echo "  3. View logs: kubectl logs -n shieldstral -l app=shieldstral -f"
echo "  4. Scale manually: kubectl scale deployment shieldstral-deployment -n shieldstral --replicas=5"
echo ""
echo "Docs: See GUIDE.md for troubleshooting and scaling instructions"
