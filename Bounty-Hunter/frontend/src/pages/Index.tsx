import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { useNavigate } from "react-router-dom";
import { Rocket, Brain, Database, TrendingUp } from "lucide-react";
import ChallengeDialog from "@/components/ChallengeDialog";

const Index = () => {
  const navigate = useNavigate();

  return (
    <div className="min-h-screen">
      {/* Hero Section */}
      <section className="relative overflow-hidden py-20 px-6">
        <div className="absolute inset-0 bg-gradient-to-br from-primary/10 via-secondary/10 to-transparent" />

        <div className="max-w-6xl mx-auto relative z-10">
          <div className="text-center space-y-6">
            <div className="inline-block p-3 bg-card rounded-full mb-4 motion-safe:animate-float">
              <Rocket className="w-12 h-12 text-primary" />
            </div>

            <h1 className="text-5xl md:text-7xl font-bold">
              <span className="bg-gradient-to-r from-primary via-secondary to-primary bg-clip-text text-transparent">
                Exoplanet Detection
              </span>
            </h1>

            <h2 className="text-3xl md:text-4xl font-semibold text-foreground/90">2025 NASA Space Apps Challenge</h2>

            <p className="text-xl text-muted-foreground max-w-3xl mx-auto leading-relaxed">
              Harness the power of AI and machine learning to automatically analyze space-based mission data and
              discover new worlds beyond our solar system.
            </p>

            <div className="flex gap-4 justify-center pt-6">
              <Button
                size="lg"
                onClick={() => navigate("/data")}
                className="bg-primary hover:bg-primary/90 text-primary-foreground shadow-lg hover:shadow-[var(--glow-cyan)] transition-all"
              >
                Start Analysis
              </Button>
              <ChallengeDialog />
            </div>
          </div>
        </div>
      </section>

      {/* Features Section */}
      <section className="py-20 px-6">
        <div className="max-w-6xl mx-auto">
          <h3 className="text-3xl font-bold text-center mb-12">Advanced Exoplanet Detection System</h3>

          <div className="grid md:grid-cols-3 gap-8">
            <Card className="bg-card border-border hover:border-primary/50 transition-all">
              <CardContent className="pt-6">
                <div className="p-3 bg-primary/10 rounded-lg w-fit mb-4">
                  <Brain className="w-8 h-8 text-primary" />
                </div>
                <h4 className="text-xl font-semibold mb-2">Neural Network</h4>
                <p className="text-muted-foreground">
                  A convolutional neural network, trained on labelled signals from NASA's Kepler mission.
                </p>
              </CardContent>
            </Card>

            <Card className="bg-card border-border hover:border-primary/50 transition-all">
              <CardContent className="pt-6">
                <div className="p-3 bg-secondary/10 rounded-lg w-fit mb-4">
                  <Database className="w-8 h-8 text-secondary" />
                </div>
                <h4 className="text-xl font-semibold mb-2">Data Analysis</h4>
                <p className="text-muted-foreground">
                  Upload Kepler catalogue rows and FITS light curves, then inspect each transit the model scored.
                </p>
              </CardContent>
            </Card>

            <Card className="bg-card border-border hover:border-primary/50 transition-all">
              <CardContent className="pt-6">
                <div className="p-3 bg-accent/10 rounded-lg w-fit mb-4">
                  <TrendingUp className="w-8 h-8 text-accent" />
                </div>
                <h4 className="text-xl font-semibold mb-2">Measured Accuracy</h4>
                <p className="text-muted-foreground">
                  96.3% accuracy and 0.989 AUC on 1,574 Kepler signals held back from training.
                </p>
              </CardContent>
            </Card>
          </div>
        </div>
      </section>

      {/* Mission Context */}
      <section className="py-20 px-6 bg-card/30">
        <div className="max-w-4xl mx-auto">
          <h3 className="text-3xl font-bold mb-8">The Challenge</h3>

          <div className="space-y-4 text-muted-foreground leading-relaxed">
            <p>
              Data from several different space-based exoplanet surveying missions have enabled discovery of thousands
              of new planets outside our solar system, but most of these exoplanets were identified manually.
            </p>

            <p>
              With advances in artificial intelligence and machine learning (AI/ML), it is possible to automatically
              analyze large sets of data collected by these missions to identify exoplanets. This project applies a
              neural network trained on NASA's open Kepler data to new signals from the same mission.
            </p>

            <p>
              The system utilizes the "transit method" for exoplanet detection, where scientists detect a decrease in
              light when a planetary body passes between a star and the surveying satellite. The model looks at the
              shape of that dip, both close up and across the whole orbit, to separate likely planets from false
              positives such as eclipsing binary stars.
            </p>
          </div>

          <div className="mt-8 text-center">
            <Button
              size="lg"
              onClick={() => navigate("/data")}
              className="bg-gradient-to-r from-primary to-secondary hover:opacity-90 text-primary-foreground"
            >
              Explore the Data Platform
            </Button>
          </div>
        </div>
      </section>
    </div>
  );
};

export default Index;
