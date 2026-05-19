import React, { useState } from 'react';
import { IrisCapture as IrisData, EyePosition, EyeStatus } from '@/types';

interface IrisCaptureProps {
  onComplete: (irisData: IrisData[]) => void;
  onBack: () => void;
}

const EYE_LABELS: Record<EyePosition, string> = {
  LEFT: 'Œil gauche',
  RIGHT: 'Œil droit',
};

export default function IrisCapture({ onComplete, onBack }: IrisCaptureProps) {
  const [irisData, setIrisData] = useState<IrisData[]>([
    { position: 'LEFT', status: 'PENDING' },
    { position: 'RIGHT', status: 'PENDING' },
  ]);

  const [selectedEye, setSelectedEye] = useState<EyePosition | null>(null);
  const [isCapturing, setIsCapturing] = useState(false);

  const getIrisByPosition = (position: EyePosition): IrisData | undefined => {
    return irisData.find((iris) => iris.position === position);
  };

  const updateIris = (position: EyePosition, updates: Partial<IrisData>) => {
    setIrisData((prev) =>
      prev.map((iris) =>
        iris.position === position
          ? { ...iris, ...updates, timestamp: new Date().toISOString() }
          : iris
      )
    );
  };

  const simulateCapture = (position: EyePosition) => {
    setIsCapturing(true);
    setSelectedEye(position);

    // Simulation de capture (4 secondes)
    setTimeout(() => {
      const quality = Math.floor(Math.random() * 25) + 75; // 75-100%
      updateIris(position, {
        status: 'CAPTURED',
        quality,
        image: `data:image/png;base64,simulated_iris_${position}`,
      });
      setIsCapturing(false);
      setSelectedEye(null);
    }, 4000);
  };

  const handleHandicap = (position: EyePosition) => {
    updateIris(position, {
      status: 'BLIND',
      reason: 'Handicap visuel',
    });
  };

  const handleValidate = () => {
    const allCaptured = irisData.every((iris) => 
      iris.status === 'CAPTURED' || iris.status === 'BLIND'
    );
    
    if (allCaptured) {
      onComplete(irisData);
    }
  };

  const canProceed = irisData.every((iris) => 
    iris.status === 'CAPTURED' || iris.status === 'BLIND'
  );

  const getStatusColor = (status: EyeStatus) => {
    switch (status) {
      case 'PENDING': return 'text-gray-500';
      case 'CAPTURED': return 'text-green-600';
      case 'BLIND': return 'text-orange-600';
      case 'FAILED': return 'text-red-600';
      default: return 'text-gray-500';
    }
  };

  const getStatusIcon = (status: EyeStatus) => {
    switch (status) {
      case 'PENDING': return '⏳';
      case 'CAPTURED': return '✅';
      case 'BLIND': return '👁️‍🗨️';
      case 'FAILED': return '❌';
      default: return '⏳';
    }
  };

  return (
    <div className="max-w-4xl mx-auto p-6">
      <div className="bg-white rounded-lg shadow-lg p-6">
        <div className="flex items-center justify-between mb-6">
          <div>
            <h2 className="text-2xl font-bold text-gray-900">Capture d'iris</h2>
            <p className="text-gray-600 mt-1">
              Positionnez vos yeux face à la caméra pour la capture
            </p>
          </div>
          <button
            onClick={onBack}
            className="px-4 py-2 text-gray-600 hover:text-gray-800 transition-colors"
          >
            ← Retour
          </button>
        </div>

        {/* Instructions */}
        <div className="mb-6 p-4 bg-blue-50 border border-blue-200 rounded-lg">
          <h3 className="font-semibold text-blue-900 mb-2">Instructions de capture</h3>
          <ul className="text-sm text-blue-800 space-y-1">
            <li>• Positionnez-vous face à la caméra à une distance de 30-50 cm</li>
            <li>• Regardez directement la caméra, les deux yeux bien visibles</li>
            <li>• Gardez les yeux ouverts et évitez de cligner pendant la capture</li>
            <li>• Assurez-vous que la zone est bien éclairée</li>
          </ul>
        </div>

        {/* Zone de capture simulée */}
        <div className="mb-6">
          <div className="flex items-center justify-center p-8 bg-gray-50 rounded-lg border-2 border-dashed border-gray-300">
            <div className="text-center">
              <div className="text-6xl mb-4">👁️</div>
              <p className="text-lg text-gray-600 mb-4">
                Zone de capture d'iris
              </p>
              <p className="text-sm text-gray-500">
                Cliquez sur "Capturer" pour chaque œil
              </p>
            </div>
          </div>
        </div>

        {/* Statut des yeux */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-6">
          {irisData.map((iris) => (
            <div
              key={iris.position}
              className={`p-4 border-2 rounded-lg ${
                selectedEye === iris.position
                  ? 'border-blue-500 bg-blue-50'
                  : 'border-gray-200'
              }`}
            >
              <div className="flex items-center justify-between mb-2">
                <h3 className="font-semibold text-gray-900">
                  {EYE_LABELS[iris.position]}
                </h3>
                <span className={`text-2xl ${getStatusColor(iris.status)}`}>
                  {getStatusIcon(iris.status)}
                </span>
              </div>

              <div className="space-y-2">
                <div className="text-sm text-gray-600">
                  Statut: <span className={getStatusColor(iris.status)}>
                    {iris.status}
                  </span>
                </div>

                {iris.quality && (
                  <div className="text-sm text-gray-600">
                    Qualité: {iris.quality}%
                  </div>
                )}

                {iris.reason && (
                  <div className="text-sm text-orange-600">
                    Raison: {iris.reason}
                  </div>
                )}

                {iris.timestamp && (
                  <div className="text-xs text-gray-500">
                    {new Date(iris.timestamp).toLocaleString()}
                  </div>
                )}

                {/* Actions */}
                <div className="flex gap-2 mt-3">
                  {iris.status === 'PENDING' && (
                    <>
                      <button
                        onClick={() => simulateCapture(iris.position)}
                        disabled={isCapturing}
                        className="px-3 py-1 text-sm bg-blue-600 text-white rounded hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
                      >
                        {isCapturing && selectedEye === iris.position ? 'Capture...' : 'Capturer'}
                      </button>
                      <button
                        onClick={() => handleHandicap(iris.position)}
                        className="px-3 py-1 text-sm bg-orange-100 text-orange-700 rounded hover:bg-orange-200 transition-colors"
                      >
                        Handicap
                      </button>
                    </>
                  )}

                  {iris.status === 'FAILED' && (
                    <button
                      onClick={() => updateIris(iris.position, { status: 'PENDING' })}
                      className="px-3 py-1 text-sm bg-blue-100 text-blue-700 rounded hover:bg-blue-200 transition-colors"
                    >
                      Réessayer
                    </button>
                  )}
                </div>
              </div>
            </div>
          ))}
        </div>

        {/* Aperçu des captures */}
        {irisData.some((iris) => iris.status === 'CAPTURED') && (
          <div className="mb-6">
            <h3 className="text-lg font-semibold mb-4">Aperçu des captures</h3>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {irisData.map((iris) => (
                <div key={iris.position} className="text-center">
                  <h4 className="font-medium mb-2">{EYE_LABELS[iris.position]}</h4>
                  {iris.image ? (
                    <img
                      src={iris.image}
                      alt={`Iris ${iris.position}`}
                      className="w-32 h-32 mx-auto border border-gray-300 rounded-lg object-cover"
                    />
                  ) : (
                    <div className="w-32 h-32 mx-auto border border-gray-300 rounded-lg bg-gray-100 flex items-center justify-center">
                      <span className="text-gray-500">Aucune image</span>
                    </div>
                  )}
                  <p className="text-sm text-gray-600 mt-2">
                    Qualité: {iris.quality || 'N/A'}%
                  </p>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Actions */}
        <div className="flex justify-between">
          <button
            onClick={onBack}
            className="px-6 py-3 text-gray-600 hover:text-gray-800 transition-colors"
          >
            ← Retour
          </button>

          <button
            onClick={handleValidate}
            disabled={!canProceed}
            className={`px-6 py-3 rounded-lg transition-colors ${
              canProceed
                ? 'bg-green-600 text-white hover:bg-green-700'
                : 'bg-gray-300 text-gray-500 cursor-not-allowed'
            }`}
          >
            Valider et continuer →
          </button>
        </div>
      </div>
    </div>
  );
}