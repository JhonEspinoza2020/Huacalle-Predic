"""Características derivadas solo del corte B1; sin historia futura ni ordinalizar notas."""
import numpy as np
from sklearn.base import BaseEstimator,TransformerMixin


class B1Features(BaseEstimator,TransformerMixin):
    def fit(self,X,y=None): return self

    def transform(self,X):
        a=np.asarray(X,dtype=float)
        total=np.sum(a[:,6:10],axis=1)
        def ratio(numerator,denominator):
            return np.divide(numerator,denominator,out=np.full(len(a),np.nan),where=denominator>0)
        return np.column_stack([a,ratio(a[:,9],total),ratio(a[:,8]+a[:,9],total),
                                ratio(a[:,1],a[:,4]),np.isnan(a).sum(axis=1)])
